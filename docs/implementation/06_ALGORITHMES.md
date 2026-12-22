# 06 — Pseudocode de référence : Kernel et Hands

Ce document donne l'ordre exact des opérations, indépendamment des primitives de programmation. Le code implémente erreurs typées et tests pour toutes les branches. Les étapes I/O sont hors transaction.

## Admission et déduplication

```text
SUBMIT(client_command, authenticated_context):
  validate client schema; reject reserved fields
  derive tenant and principal from authenticated_context
  check scoped command lookup; if existing:
    same semantic digest AND current read right => return original ack
    else CONFLICT or DENIED
  resolve workflow manifest/catalog by pinned revision
  compute effective mandate = intersection rights, capability, data, destination, policy
  validate criteria, limits, deadline and graph
  begin T1; recheck duplicate + current state
    insert immutable manifest/mandate, Run ADMITTED
    append RunAdmitted and checkpoint; deterministic initial task graph
    transition READY if prerequisites met; write ack + outbox
  commit; return ack (not success)
```

## Claim, execute, commit

```text
CLAIM(worker):
  begin T2
    eligible = ready tasks of non-terminal run, current generation
    filter dependencies, deadline, policy refs and quotas
    fair-select from per-tenant ready set
    atomically reserve max bounded units; allocate next fencing token
    assign lease_until and input sequence; persist attempt
  commit; return immutable StepInput

EXECUTE(input):
  revalidate worker and context; read scoped snapshot
  run pure node OR invoke provider gateway OR prepare Hand intent
  return typed AttemptResult (never direct state mutation)
  validate output; persist pending output in T3

COMMIT_BOUNDARY(run, step_set):
  begin T4; lock run
    compare sequence/generation/fence and terminal guard
    select valid pending writes of expected tasks
    if required pending unresolved: WAITING or no progress, not success
    validate all writes/contracts/scopes; canonical order
    compute reducers pure; validate result and resulting routes
    apply state delta and derive canonical state hash
    append event rows + checkpoint + task states + settlement + outbox
  commit; expose projected state asynchronously
```

Do not run provider/tools inside T4. Same write identity + digest is idempotent; if different digest conflict. A task result completed after lease expiry can't commit; pending validated response may be reused only through explicit adoption by new valid attempt.

## Routing / completion

Filter eligible edges deterministically by current state, policy, budget, tool scope, node status. If unique legal route: choose without LLM. If semantic ambiguity: model may propose candidate IDs only; validate against eligible set; one bounded repair, then deterministic fallback or interrupt. Replan proposals validate DAG, capability, budget, deadlines and existing completed work before revision commit. Finalizer:
- all mandatory hard criteria + required receipts confirmed + admissible verdict ACCEPT => SUCCEEDED.
- permitted subset and reported limits => PARTIAL.
- otherwise repair within bounds, WAITING scoped clarification/approval, or FAILED.
No "successful by exhaustion".

## Effect dispatch

```text
PREPARE(proposal):
  derive target and model args validated against registered ToolSpec
  reject reserved fields, untrusted or disallowed data
  canonical intent digest = version + principal + run + logical operation +
    tool revision + target + model args + scope + risk + policy decision ref
  create immutable operation ID and stable idempotency key before effect (T7)
  if equivalent key already recorded: compare digest; reuse observation, not another send
  if approval needed and no valid approval: persist interrupt; WAITING

DISPATCH(operation_id):
  consult current authority and validate approval outside storage tx
  begin T8
    lock intent; check state and no prior confirmed/ambiguous dispatch
    verify run active, generation/fence, deadline, decision freshness, scope, digest
    if deny, record denial and stop
    atomically bind/consume approval and record DISPATCHED
  commit
  call scoped adapter outside tx using stable idempotency key + fence when supported
  capture receipt/timeout; validate, persist in T9
  if response ambiguous or lost: ledger UNKNOWN; no blind retry
  enqueue followup only if still authorized
```

UNKNOWN may arise from crash after dispatch record even before socket action. Reconciliation rules: query read-only by operation key/reference; positive receipt => CONFIRMED; definitive proof no effect and safe retry + fresh authority => eligible retry under same idempotency key (new approval if scope/expiry requires); no proof => WAITING/reconciliation or supervised closure. Compensation is new governed operation, not a status reset. Do not let generic timeout retry policies re-call non-idempotent tools.

## Leases, recovery, cancellation

Recovery loads last verified checkpoint and journal suffix, validates hash and event schema versions. Discover expired attempts: fence old attempt, release/reconcile reservation according to actual known and uncertain usage, reschedule unfinished pure work if admissible. Inspect DISPATCHED lacking definitive receipt => UNKNOWN. Adopt only valid pending work for same input/versions; never call provider/tool solely to reconstruct history.

Cancel transaction sets CANCEL_REQUESTED and new generation; any claim/dispatch/commit with old generation denied. Request cancellation of workers where possible; record late external receipts and keep reconciliation ledger. Mark CANCELLED only after leases closed/expired and unknown effects handed to supervised reconciliation. Never imply rollback of real effects.

## Replay and forks

REPLAY(load events and snapshots, pinned reducers):
- prohibit access to live providers and Hands with explicit no-effect execution context
- reconstruct from valid checkpoint and recorded event payloads, compare hashes
- if inaccessible or missing revision/payload, REPLAY_UNAVAILABLE, not fabricate
- zero new external effects and no mutation of original branch.

FORK_SIMULATION creates new run/mandate with parent checkpoint, fake adapters, isolated artifact namespace; no historical approval inheritance. The profile may permit new explicitly authorized read/model calls only where simulation constraints permit; fake-only default for tests. FORK_LIVE requires new authenticated mandate, new approval and review of ledger to avoid accidental repeated business actions.

## Fault points

Name injection points F01 before TX2, F02 after claim, F03 before pending, F04 after pending, F05 before commit, F06 after commit before ack/relay, F07 after intent, F08 after dispatch record before external call, F09 external effect applied but receipt missing, F10 receipt durable before step commit, F11 stale worker late result/receipt, F12 after outbox publish before ack, F13 during cancellation/revocation. Simulate actual process termination and restart when possible, not only thrown exceptions; verify durable state and effect counter.
