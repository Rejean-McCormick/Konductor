# 05 — Stockage relationnel et transactions

Schéma logique de référence à transformer en migrations. Namespace multi-tenant sur toutes les ressources susceptibles de contenir des données. SQLite local : FK activées, transaction explicite pour writer, verrouillage concurrent qualifié. PostgreSQL : contraintes, FK, CAS et verrou de lignes selon plan ; tests sous vraie base avant déclarer TEAM.

## Tables et contraintes

| Table | Clé principale / champs essentiels | Unicité et index |
|---|---|---|
| runs | tenant_id, run_id, thread_id, mission_ref, manifest_ref, mandate_ref, status, sequence, generation, current_checkpoint_id | PK tenant+run ; idx state+updated_at, thread |
| commands | tenant, principal, command_id, digest, ack_ref, accepted_at | PK tenant+principal+command ; collision digest = CONFLICT |
| journal | tenant, run_id, sequence, event_id, type, schema_version, time, payload_ref, state_hash? | PK tenant+run+sequence ; unique event_id ; append only |
| checkpoints | tenant, run_id, checkpoint_id, sequence, parent_ref, state_ref, state_hash | unique run+sequence ; immutables, foreign journal sequence |
| plans | tenant, run_id, plan_id, revision, parent_revision, manifest_ref | unique tenant+plan+revision |
| tasks | tenant, run, task_id, plan_rev, status, deadline, scope_ref, output_ref, required, priority | idx READY+deadline+priority ; task belongs run |
| dependencies | tenant, run, task_id, dependency_id, required_version | FK tasks same tenant/run ; unique pair |
| attempts | tenant, run, step_id, attempt_id, task_id, generation, fence, lease_until, worker_id, status, input_seq, reservation_id | unique active lease per logical step ; CAS fence |
| pending_writes | tenant, run, step_id, attempt_id, write_index, value_ref, digest, status | unique attempt+write_index; immutable pending |
| budgets | tenant, run, unit, limit_atomic, reserved_atomic, used_atomic, uncertain_atomic, currency? | checks nonnegative, reserve under lock/CAS; unit+currency pinned |
| reservations | tenant, reservation_id, run, parent_id?, task_id?, vector_ref, status, settlement_ref | idempotence, FK parent same tenant scope |
| interrupts | tenant, run, interrupt_id, kind, target_ref, expiry, state, response_ref | unique consumption, idx open expiry |
| effect_intents | tenant, run, operation_id, step_id, idempotency_key, args_digest, approval_digest, status, version, target_ref | unique tenant+connector+idempotency_key scope; mismatch conflict |
| effect_dispatches | tenant, operation_id, dispatch_attempt, fence, sent_at, state | unique operation+attempt ; write before external call |
| effect_receipts | tenant, operation_id, receipt_id, attempt_id, status, remote_ref?, evidence_ref | unique receipt_id; append-only |
| approvals | tenant, operation_id, approval_id, digest, request_ref, status, expiry, consumed_at? | CAS for decision consumption; target digest unchanged |
| artifact_versions | tenant, artifact_id, version, content_hash, blob_ref, owner, lifecycle, sidecar_ref | PK tenant+artifact+version, integrity hash |
| evidence | tenant, evidence_id, source_ref, revision, observation_ref, status | immutable observation, scope |
| memory_candidates | tenant, candidate_id, source, status, scope, expiry, review_ref | idx scope+status+expiry |
| outbox | tenant, event_id, sequence, payload_ref, destination, status, lease, retry_due | unique destination+event_id ; index ready |
| projections | tenant, run_id, watermark, state_ref, updated_at | CAS monotone watermark; reconstructible |
| catalog_versions | type, id, version, digest, schema_ref, visibility, lifecycle | immutable version, explicit scope |
| model_invocations | tenant, run, invocation_id, task, context_digest, model/ref, status, usage_ref | unique invocation id & attempt; uncertain usage persisted |
| retention_jobs | tenant, object_ref, requested_by, policy_ref, state, evidence_ref | explicit authority and incremental delete/purge |
| schema_versions | migration_id, applied_at, digest | version pinned & checked at boot |

All tables use explicit schema version. Logical FK references must be enforced or validated in transaction, not assumed from JSON key names. Scoped joins and composite keys prevent cross-tenant linkage. For high-volume indexes add actual profile benchmarks. Journal transitions authoritative; receipt journal append-only can continue after run terminal without modifying run state. State hash is over machine projection excluding presentation.

## Transaction boundaries (no external I/O inside DB transaction)

| Tx | Atomic work |
|---|---|
| T1 admit | dedup command/digest, validate scope snapshot, insert run/mandate/manifest, initial journal event/checkpoint, ack, outbox |
| T2 claim | lock/CAS run/task eligible, reserve budget, allocate fence+lease, attempts, scheduling journal |
| T3 pending | validate attempt/fence/refs, persist outputs and writes with digest; no committed state change |
| T4 boundary commit | verify expected run sequence + fence + ready set, reducer output, update state/journal/checkpoint/task/settlement/outbox together |
| T5 interrupt | persist condition, state WAITING and event + ack in same tx |
| T6 approval decision | check version/digest/expiry/current status, persist verified decision/interrupt resolution event |
| T7 effect prepare | immutable intent, key digest and authorization requirement, ledger/event |
| T8 dispatch claim | revalidated policy decision (outside DB call, bounded freshness and exact digest), CAS intent/version, approval consumption when required, dispatch record before call |
| T9 receipt | append received observation idempotently, reconcile ledger, schedule follow-up if admissible; cannot authorize by receipt |
| T10 cancel | command dedup, set generation/status, prevent new claims/dispatch, mark tasks and transfer uncertainties |
| T11 relay | claim outbox row with lease; publish external outside tx; ack separately |
| T12 retention | mark revoked or purge intent, isolate data access first, delete/purge derivatives idempotently under policy; preserve allowable tombstones |

Failure after TX8 before call is conservatively UNKNOWN unless the runtime can prove no dispatch was possible; restart queries/reconciles before retry. A stale receipt is still recorded: it can represent an actual world effect. Concurrent worker old fence never commits state. External store blobs are prewritten, hashed and scoped; crash leaves collectible orphans, never missing valid blob references.

## Isolation and policy freshness

No distributed transaction with external authorities. A fresh decision is bound to the exact intent; the CAS dispatch checks local authorization state, deadline, generation and expiry in the same transaction. Where revocation can race externally, service authorization/fencing at target or broker is required for high-risk; otherwise disable automatic action according to risk policy. Document this limitation; never claim impossible instant revocation of an in-flight remote call.

## Migrations and persistence validation

Create forward migration versions, no destructive migration without explicit authority. Local disposable fixtures can be created/reset only in test-owned temp dirs. Test clean bootstrap, re-open, integrity and old version compatibility; PostgreSQL upgrade and rollback if applicable. Journal snapshots preserve original schema versions and event decoders. A read projection is rebuilt from journal, not trusted on restore. Never use database uniqueness alone as proof of exactly-once remote action.
