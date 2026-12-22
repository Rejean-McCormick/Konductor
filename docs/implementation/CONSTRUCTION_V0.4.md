# Konductor 0.4.0.dev0 — comprehensive construction increment

**Historical construction report.** The subsequent [local test campaign](../evidence/LOCAL_TEST_V0.4.md) has now run and fixed three reproducible issues. The statements about deferred tests below refer to the initial construction snapshot.

**Architecture reference:** v2.0 (unchanged). **Delivery date:** 2026-12-21.
This increment prioritizes writing and integrating source code. No runtime, functional,
integration, load, sandbox, migration, network or end-to-end test was executed for this delivery.
Python AST syntax and JavaScript syntax are checked independently of runtime qualification.

## Scope of changes

| Surface | Source changes | Related tickets |
|---|---|---|
| Native computation | Bounded literal/select/count/project/filter/merge/digest operations, strict bundle parser, required hard criteria and evaluator dependencies | K004, K010, K011, K029, K031 |
| Router | Eligibility checks against real workflow structures and initial reservation estimates; optional semantic proposal constrained to eligible workflows; explicit simulated export never silently dropped | K013, K029 |
| Durable plan | Versioned additions and limited replacement of unstarted optional computations; immutable old task identity, prior PlanRevision reference, active plan snapshots and report provenance; GET plans and CLI/SDK/console support | K008, K017, K018, K030, K032 |
| Agent and model | Agent pins in admitted manifest and ABI, capability/profile guard, proposal history, invocation binding, conservative input reservation, single half-open circuit probe | K026, K028, K037 |
| External effects | Exact lease-to-task binding, concurrent intent argument check, digest and fresh authorization before dispatch, pinned reconciliation response validation | K021–K024 |
| Recovery | Close in-flight attempt reservations and fence tasks/descendants on deadline; migration hash verification before DDL, no reapplication of known migrations | K007, K019, K039, K045 |
| HTTP/SDK | Streaming body bound, canonical JSON ingress, exact loopback origin parsing, terminal journal drain, cursor-checked SDK pagination, bounded HTTP responses, deny cross-origin redirects, HTTPS for remote SDK | K003, K035, K036 |
| Operator | Active plan/proposal/projection views, constrained plan editor, agent clarification input, serialized interactions, expanded CLI and SDK routes | K036, K037 |
| Owner adapters | Pinned owner contract verification, local profile inventory, contract shape and response validation; no automatic enabling, injected authority verifier required | K041–K043 |
| Operations | Health reports actual schema hashes and configured capabilities, explicit offline backup acknowledgement, circuit probe, local bootstrap tooling | K001, K044–K046 |
| Qualification | All 40 Q scenarios have a candidate check file; bounded opt-in campaign runner with structured reports, exclusions for external tests, static inventory, additional regression checks | K002, K038, K047, K048 |

## Next-phase commands

From a fresh Python 3.12 environment:

```sh
python -m pip install -e '.[dev,http,auth]'
python scripts/inspect_source.py
konductor qualify --repo .
# Explicitly starts local synthetic checks; do NOT run on valuable data.
konductor qualify --repo . --output qualification-v04
# Or select specific scenarios:
konductor qualify --repo . --scenario Q01 --scenario Q08 --output focused-report
python -m pytest -q -m "not live and not postgres and not load and not sandbox_real"
```

The campaign runner writes observed check counts, scenario statuses and report hashes.
Even a successful check returns CHECKS_PASSED_REVIEW_REQUIRED, not a normative Q PASS.
Every scenario still requires independent review against its normative requirements;
a local simulation cannot establish external or production qualification.
The source inventory does not install the application or exercise runtime behavior.

## Remaining boundaries and nonclaims

* K041–K043: owner-approved protocol profiles, authenticating authority, transports,
  credentials, and TCK fixtures are not supplied. Each integration remains disabled.
  The generic owner-package inspector is offline; its presence is not protocol interoperability.
* K001/K047: hash-lock generation and release tooling exist. Actual resolved locks,
  clean installs, SBOM from the target environment, owner signature and proof
  of promotion are still missing. Do not use synthetic locks or qualification claims.
* K038–K048: Q fixtures are starting points. Real PostgreSQL contention/RLS, isolated
  container enforcement, UI/browser accessibility, release migration, provider/worker
  load, multi-tenant cell capacity, backup/restore RPO/RTO, security redaction and
  live integration gates still need real authorized environments. Some Q files
  exercise only one local prerequisite. No final qualification or certification.
* Native workflows and evidence rules remain centered on the reference document-audit
  use case. Generic application-specific effect handlers/evaluators, owner mandates and
  arbitrary domain adapters are not supplied. D3/D4 do not grant extra permissions.
* Dynamic plan replacement is intentionally conservative: optional, unstarted local
  computation only, not general in-flight supersession or live replanning.
* Active v0.3 runs require explicit migration/rerun from an approved checkpoint; v0.4
  must not silently continue them. New run snapshots contain active_plan. Source
  migrations remain unchanged to preserve migration digests. Backup and review first.
* No live deployment, external activation or remote repository push was performed.
