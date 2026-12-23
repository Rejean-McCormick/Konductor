"""Recovery across a wave boundary using only local SQLite and fake providers."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from konductor.adapters.auth.local import local_principal
from konductor.bootstrap import build_runtime
from konductor.contracts.errors import ErrorCode, KonductorError
from konductor.contracts.ids import FakeClock
from konductor.domain.models import StepResult
from konductor.ops.config import Config
from konductor.protocol.commands import mission_command
from konductor.protocol.demo import DOCUMENTS


class ParallelRecoveryTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.config = Config(Path(folder.name) / "runtime")
        self.clock = FakeClock()
        self.p = local_principal()
        self.rt = build_runtime(self.config, clock=self.clock)
        refs = [self.rt.artifacts.put(self.p, text.encode()) for text in DOCUMENTS.values()]
        cmd = mission_command(self.rt, refs, "Synthetic qualification", workflow="audit-docs-parallel")
        self.rid = self.rt.kernel.submit(self.p, cmd)["run_id"]
        self.rt.kernel.tick(self.p, self.rid)  # Inventory completed, both analyzers ready.

    def assert_closed(self, *, used, uncertain):
        kernel = self.rt.kernel
        current = kernel.inspect(self.p, self.rid)
        self.assertEqual(current["status"], "FAILED")
        state = current["state"]
        self.assertTrue(all(t["status"] in {"COMPLETED", "FAILED"} for t in state["tasks"]))
        self.assertFalse(any(b["reserved"] for b in state["budgets"]))
        calls = next(b for b in state["budgets"] if b["unit"] == "model_calls")
        self.assertEqual((calls["used"], calls["uncertain"]), (used, uncertain))
        with self.rt.store.read() as tx:
            for table, statuses in (("attempts", {"CLAIMED", "STARTED", "RESULT_RECORDED"}),
                                    ("reservations", {"RESERVED"})):
                rows = tx.all(f"SELECT status FROM {table} WHERE tenant=? AND run_id=?",
                              (self.p.tenant_id, self.rid))
                self.assertFalse(statuses.intersection(row["status"] for row in rows))
        self.assertEqual(kernel.replay(self.p, self.rid)["state"], state)
        self.clock.advance(1801)
        repeated = kernel.tick(self.p, self.rid)
        self.assertEqual(repeated["sequence"], current["sequence"])
        self.assertEqual(repeated["state"], state)

    def test_expired_first_worker_and_second_result_survive_restart(self):
        k = self.rt.kernel
        k.scheduler.claim(self.p, self.rid, "lost")
        k.tick(self.p, self.rid, "finished")
        self.clock.advance(61)
        self.rt = build_runtime(self.config, clock=self.clock)
        self.rt.kernel.tick(self.p, self.rid)
        self.assert_closed(used=1, uncertain=1)

    def test_expired_second_worker_with_first_result_recorded(self):
        k = self.rt.kernel
        k.tick(self.p, self.rid, "finished")
        k.scheduler.claim(self.p, self.rid, "lost")
        self.clock.advance(61)
        k.tick(self.p, self.rid)
        self.assert_closed(used=1, uncertain=1)

    def test_unexpired_sibling_is_fenced_and_accounted(self):
        k = self.rt.kernel
        k.scheduler.claim(self.p, self.rid, "lost")
        self.clock.advance(30)
        sibling = k.scheduler.claim(self.p, self.rid, "still-running")
        self.clock.advance(31)
        k.tick(self.p, self.rid)
        with self.assertRaises(KonductorError) as err:
            k.committer.pending(self.p, sibling, StepResult())
        self.assertEqual(err.exception.code, ErrorCode.STALE_FENCE)
        self.assert_closed(used=0, uncertain=2)

    def test_deadline_keeps_actual_consumption_of_recorded_result(self):
        k = self.rt.kernel
        k.scheduler.claim(self.p, self.rid, "lost")
        k.tick(self.p, self.rid, "finished")
        self.clock.advance(1801)
        k.tick(self.p, self.rid)
        self.assert_closed(used=1, uncertain=1)

    def test_healthy_parallel_barrier_still_commits(self):
        k = self.rt.kernel
        k.tick(self.p, self.rid, "first")
        state = k.tick(self.p, self.rid, "second")["state"]
        self.assertEqual(state["status"], "READY")
        self.assertFalse(any(b["reserved"] for b in state["budgets"]))
        self.assertEqual([t["status"] for t in state["tasks"] if t["kind"] == "ANALYZE"],
                         ["COMPLETED", "COMPLETED"])

    def claim_with_ambiguous_dispatch(self):
        # Seed only the durable state recovery reads, without executing any effect.
        claim = self.rt.kernel.scheduler.claim(self.p, self.rid, "ambiguous")
        with self.rt.store.transaction() as tx:
            tx.execute(
                "INSERT INTO effect_intents(tenant,run_id,operation_id,task_id,status,binding,"
                "digest,args,idempotency_key,dispatch_count) VALUES(?,?,?,?,?,?,?,?,?,?)",
                (self.p.tenant_id, self.rid, "simulated", claim.task_id, "DISPATCHED",
                 "{}", "synthetic", "{}", "simulated-key", 1))

    def assert_ambiguous(self):
        with self.rt.store.read() as tx:
            row = tx.must("SELECT status,dispatch_count FROM effect_intents WHERE tenant=? AND run_id=?",
                          (self.p.tenant_id, self.rid))
            self.assertEqual((row["status"], row["dispatch_count"]), ("UNKNOWN", 1))

    def test_fatal_loss_with_ambiguous_dispatch_ends_run_but_keeps_ledger(self):
        k = self.rt.kernel
        k.scheduler.claim(self.p, self.rid, "lost")
        self.claim_with_ambiguous_dispatch()
        self.clock.advance(61)
        k.tick(self.p, self.rid)
        self.assert_ambiguous()
        self.assert_closed(used=0, uncertain=2)

    def test_ambiguous_dispatch_without_fatal_loss_keeps_waiting(self):
        self.claim_with_ambiguous_dispatch()
        self.clock.advance(61)
        state = self.rt.kernel.tick(self.p, self.rid)
        self.assert_ambiguous()
        self.assertEqual(state["status"], "WAITING")
