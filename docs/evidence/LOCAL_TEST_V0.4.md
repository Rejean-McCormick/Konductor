# Local test campaign — 21 December 2026

**Runtime:** 0.4.0.dev0, revised local-tested snapshot. **Python:** 3.12.16.
**Profile:** local-sim. All mission data was synthetic; no real model providers,
external tools, proprietary integrations, live deployment, PostgreSQL staging or real
container sandbox were activated.

## Observed results

A clean isolated virtual environment installed the editable project with
`.[dev,http,auth]`. `pip check` found no broken requirements. The full selected
local suite finished with **87 passed, zero failed, one deselected**, in 21.98 s.
The deselected test is marked `sandbox_real`; it requires a separate authorized
container execution environment. A deprecation warning from Starlette's TestClient
regarding httpx remains. It did not fail a test.

The suite includes local candidate checks for Q01–Q40, not full formal qualification
of all normative requirements. See [local results](v04-local/LOCAL_RESULTS.json),
[JUnit](v04-local/PYTEST.xml), [tested source hashes](v04-local/TESTED_SOURCE.json),
and [installed package versions](v04-local/INSTALLED_VERSIONS.json). Version
inventory is not a hash-pinned reproducible lock.

## Defects found then corrected

1. The initial pytest collection failed because two test modules shared a base name.
   Changed pytest import mode to importlib. All 81 original selected cases then passed.
2. A synthetic worker lease forged with a sibling task identity was incorrectly
   accepted by Committer.pending. Added tenant, owner, run, task, reservation,
   generation, node and status binding; tightened renewal/barrier owner checks.
   The new adversarial test now passes.
3. The scheduler assigned an entire ready wave without checking its aggregate
   affordable reservation. A small input-token budget could terminate feasible work
   that should run serially. The scheduler now selects a jointly affordable wave
   and leaves other ready tasks for later waves. The regression test passes.

The additional tests exercise concurrent command CAS, concurrent budget reservation,
lease impersonation rejection, deadline accounting, authenticated HTTP, canonical body
rejection, size limits, journal streaming, and budget-limited waves.

## Additional execution

A real HTTP server was started on loopback with a synthetic local token; the SDK
verified readiness, artifact roundtrip, command deduplication, terminal success,
journal pagination, and side-effect-free verified replay. See
[SDK HTTP report](v04-local/SDK_HTTP.json).

The local synthetic D0–D4 benchmark ran five repetitions per mode.
See [benchmark](v04-local/BENCHMARK.json). Results are not evidence of real LLM
accuracy, network performance, production SLOs or commercial readiness.

## Remaining qualification

Full Q requirements, property/stress/chaos campaigns, PostgreSQL/RLS, real sandbox,
cross-system owner contract fixtures, real provider behavior, release attestation,
performance, security and DR gates remain open. No production certification and no
automatic promotion. The 48-ticket tracker remains in progress; local check evidence
does not mark a ticket DONE.

Reproduce the local suite:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev,http,auth]'
python -m pip check
python -m pytest -q -m "not live and not postgres and not load and not sandbox_real"
```

The deferred qualification runner was also invoked directly for Q03, Q27 and Q32
in the clean environment; all three returned CHECKS_PASSED_REVIEW_REQUIRED.
Q32 only exercised the local fail-closed prerequisite, not actual container isolation.
See [runner smoke report](v04-local/RUNNER_SMOKE.json).
