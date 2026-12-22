# Implementation status — 21 December 2026

Reference architecture v2.0. Runtime **0.4.0.dev0** — source construction followed by a successful local test campaign.

The [v0.4 construction report](../implementation/CONSTRUCTION_V0.4.md) records the actual changes and remaining limitations. The [v0.3 increment](../implementation/COMPLEMENTS_V0.3.md) and [v0.2 audit](../implementation/AUDIT_COUVERTURE_CODE_V0.2.md) are historical. [Machine-readable source inventory](SOURCE_INVENTORY_V0.4.json) records static inspection only. [Tracking state](../implementation/tracking/STATE.json) is authoritative for task proof and qualification.

| Surface | Source state |
|---|---|
| Kernel | Durable journal, CAS, recovery, plan revisions, typed writes, budgets, leases and effect receipts |
| Agentic execution | D0–D4 reference paths, eligible routing, bounded proposals, agent and model pins, repair and local delegation |
| Hands | Tool checks, exact approvals, effect ledger, conservative reconciliation, simulated compensation |
| Memory | Evidence/artifacts, candidate admission, retrieval, review, revocation and explicit retention |
| Protocol | HTTP, CLI, SDK, local operator console, plan and proposal views |
| Deployment | Local simulation, explicitly pinned previews, PostgreSQL/RLS source, backup and release gates |
| Integrations | Offline owner profile validation; K041–K043 blocked without owner contracts and qualification |
| Qualification | Local checks for all 40 scenarios; full normative qualification remains open; no task is DONE |

The local synthetic suite was executed in a clean Python 3.12 virtual environment: 87 passed, zero failed, one real-sandbox test deselected. Three defects were corrected (collection, lease binding and budget-aware waves). A real loopback SDK/HTTP smoke test and synthetic D0–D4 benchmark succeeded. See [local test evidence](../evidence/LOCAL_TEST_V0.4.md).

No external provider or integration, PostgreSQL staging, real sandbox, release promotion or production deployment was performed. Formal profile qualification and verified dependency locks remain open.
