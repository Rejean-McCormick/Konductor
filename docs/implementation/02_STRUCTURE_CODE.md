# 02 — Arborescence et dépendances

Chemins cibles, non assertions d'existence. Construire progressivement par backlog. Le code ne doit pas recopier les anciennes références comme dépendances.

```text
Konductor/
  pyproject.toml                # métadonnées, extras, outils, entrypoints
  requirements/                 # locks/profils ou équivalent versionné
  src/konductor/
    __init__.py
    __main__.py
    contracts/
      ids.py enums.py refs.py envelopes.py abi.py validation.py canonical.py
      errors.py states.py budgets.py
    domain/
      runs.py workflows.py tasks.py channels.py effects.py approvals.py
      artifacts.py evidence.py memory.py
    ports/
      clock.py state_store.py scheduler.py artifact_store.py models.py tools.py
      policy.py approval.py memory_index.py event_relay.py evaluator.py sandbox.py
    kernel/
      admission.py commands.py transitions.py compiler.py planner.py
      scheduler.py reservations.py reducer.py commit.py checkpoints.py
      interrupts.py recovery.py replay.py fork.py cancellation.py
    workflow/
      registry.py node_executor.py router.py handoff.py patterns.py finalizer.py
    agent/
      registry.py gateway.py contexts.py orchestration.py evaluation.py repair.py
    hands/
      registry.py mediation.py approval_gate.py dispatcher.py ledger.py reconciliation.py
    memory/
      artifacts.py evidence.py projection.py retrieval.py admission.py retention.py
    adapters/
      store/sqlite.py postgres.py
      blobs/local.py
      fake/clock.py provider.py tools.py policy.py sandbox.py
      models/base.py
      tools/local_read.py
      auth/ local.py oidc.py
      integrations/ ik.py orgo.py konfid.py dik.py spek.py mcp.py a2a.py
      ops/ telemetry.py relay.py sandbox.py
    protocol/
      api.py cli.py client.py serializers.py auth.py
    ops/
      config.py health.py doctor.py maintenance.py backup.py
    bootstrap.py              # seul composition root
  migrations/                # DB versionnée, fixture et sauvegarde
  contracts/                 # distribution de schemas depuis ABI source
  workflows/                 # bundles déclaratifs versionnés
  configs/                   # profils sans secret, local-sim par défaut
  frontend/                  # console, SDK client généré
  tests/
    unit/ contracts/ integration/ faults/ qualification/ security/ load/
    fixtures/                # copies source traçables, synthétiques
  docs/
    architecture/ implementation/ statut/ adr/ evidence/ ai/
  .github/workflows/          # CI locale et qualification conditionnelle
```

Un fichier n'est créé que lorsqu'une responsabilité réelle nécessite du code ; pas de dossiers vides ni stubs silencieux pour donner illusion de complétude.

## Graphe d'import (sens de dépendance)

```mermaid
flowchart TD
  B[bootstrap / composition] --> API[protocol / ops]
  B --> AD[adapters]
  API --> K[kernel]
  K --> W[workflow]
  K --> H[hands]
  K --> M[memory]
  K --> P[ports]
  W --> A[agent]
  W --> P
  A --> P
  H --> P
  M --> P
  AD --> P
  P --> D[domain]
  D --> C[contracts]
  K --> D
```

Règles : contracts et domain ne dépendent que des primitives admissibles ; ports importent contracts/domain, jamais adapters. Adapters implémentent ports et ne pilotent pas les transitions du kernel. Workflow, agent, hands, memory ne s'importent pas circulairement ; la composition entre plans est injectée ou orchestrée au kernel. Aucune importation directe de SQLite/PostgreSQL dans agent, workflow, protocol, hands ou domain. Seul bootstrap connaît les implémentations choisies de ports. Les commandes opérateur passent par service kernel. Le frontend n'appelle pas les adapters ni les DB.

## Responsabilité par groupe

| Owner module | Public surface | Forbidden |
|---|---|---|
| contracts | ids, refs, canonical bytes, typed schemas, errors, transitions definitions | DB, réseau, état actif |
| domain | règles et objets invariants, pure functions | effets, provider ou auth |
| kernel | admission, scheduler, transactions, commits/replay, commandes | choix de provider concret, secret brut |
| workflow | compile, route eligibility, fan-out, handoff, finalize contract | commit autonome |
| agent | model invocation proposal, context, evaluation | DB write, authorize, raw secrets |
| hands | validate intent/approval, dispatch port, receipts & reconcile | bypass Kernel, unsafe retry |
| memory | artifact version, evidence, projection, retrieval/admission | mémoire = instruction/autorité, cross-tenant |
| adapters | implémentation ports, mapping owner-specific | source de vérité concurrente |
| protocol | API/CLI/SDK, client admission, transport | métier, policy indépendante |
| ops | setup/profile/observability/health/backup/release | modifier état arbitraire |
| frontend | afficher state/projection et envoyer commandes | auth par UI, actions directes tools |

Tests architecture (K002) analysent dépendances et refusent import adapter/SQL dans domain ou agent, ainsi qu'un endpoint contournant application service. Les signatures précises sont dans [04](04_ABI_ET_CONTRATS.md). Les critères de chaque chemin sont dans le backlog.
