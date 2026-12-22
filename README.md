# Konductor

**Universal, durable, adaptive, and governed agentic AI engine.**

Konductor transforms a mission into verifiable work. It orchestrates reasoning, models, agents, tools, workflows, knowledge, and human contributions through its own execution kernel, independent of providers and frameworks. Agents operate with bounded autonomy: they propose, plan, and act within a mandate; the kernel authorizes, sequences, records, verifies, and resumes execution.

> **Reference architecture v2.0 — complete specification of the target system.** This README describes the normative behavior of the finished product, not its delivery status. The actual state of the repository and available evidence are documented in [Implementation Status](docs/statut/ETAT_REALISATION.md).

## Current Development Build

**Runtime 0.4.0.dev0 — local-tested development snapshot, not production-qualified.** The repository
contains the native runtime and candidate checks for all 40 qualification scenarios.
The local synthetic campaign passed 87 tests (one real-sandbox test excluded).
See [local test evidence](docs/evidence/LOCAL_TEST_V0.4.md). External integrations without
owner-approved contracts remain disabled.

See [v0.4 construction changes and remaining gates](docs/implementation/CONSTRUCTION_V0.4.md)
and [implementation status](docs/statut/ETAT_REALISATION.md).

```sh
python -m pip install -e ".[dev,http]"
konductor doctor
konductor serve
```

The default profile is local simulation. To inspect the deferred campaign plan without
running tests: `konductor qualify --repo .`. To run the local candidate campaign later:
`konductor qualify --repo . --output qualification-v04`.

## System Capabilities

- Deterministic execution, single model invocation, hybrid workflows, bounded autonomous agents, and adaptive teams.
- Typed, versioned, composable, and extensible workflows, dynamic plans, and isolated sub-runs.
- Transactional kernel: transition journal, checkpoints, resumption, side-effect-free replay, branching, cancellation, and recovery.
- Mediation of all model and tool calls, effect-bound approvals, isolation, access controls, budgets, and traceability.
- Context, knowledge, and experience management with provenance, immutable artifacts, validation, and governed learning.
- Contract-based evaluation of results, bounded repair, and evidence-based finalization.
- CLI, API, SDK, and operator console; integration through independent ports and proprietary profiles.
- Standalone local operation or scalable, observable, tenant-isolated shared deployment.
- Language-independent identities, decisions, and contracts.

## Architecture

```mermaid
flowchart TB
  Client[User or system] --> P[Protocol]
  P --> K[Konductor Kernel]
  K --> W[Workflow]
  W --> A[Agent and model gateway]
  A --> W
  W --> K
  K --> H[Hands / effects]
  H --> K
  K <--> M[Memory and artifacts]
  K --> O[Observability / operator]
  P --> G[Authority and policy]
  K --> G
  A --> G
  H --> G
  M --> G
```

The six functional planes remain separate. Security, policy, evaluation, traceability, and observability span all six planes. Only one logical owner commits transitions: **the Konductor Kernel**. Underlying components can be replaced without transferring authority or changing public contracts.

### Levels of Agency

| Mode | Mechanism |
|---|---|
| D0 | Deterministic function |
| D1 | Specialized model |
| D2 | Hybrid workflow |
| D3 | Bounded autonomous agent |
| D4 | Agent team or sub-workflows |

The engine selects the lowest admissible level sufficient to accomplish the mission. Agency is not synonymous with risk or authorization.

## Official Documentation

The [architecture reference entry point](docs/architecture/00_REFERENCE.md) is the primary document. It provides access to all normative contracts. The [glossary](docs/architecture/15_GLOSSAIRE.md) establishes a common vocabulary.

- [Architecture and decisions](docs/architecture/02_ARCHITECTURE.md)
- [Durable runtime](docs/architecture/03_RUNTIME_DURABLE.md)
- [Agentic execution, context, and evaluation](docs/architecture/04_AGENTIVITE_ET_QUALITE.md)
- [Security and kOA integration](docs/architecture/05_SECURITE_ET_ECOSYSTEME.md)
- [Contracts and qualification](docs/architecture/06_CONTRATS_ET_QUALIFICATION.md)
- [Protocols and interfaces](docs/architecture/07_PROTOCOL_ET_CONTRATS.md)
- [Workflows and SDK](docs/architecture/08_WORKFLOWS_ET_EXTENSION.md)
- [Models, memory, and data](docs/architecture/09_DONNEES_ET_MODELES.md)
- [Operations, deployments, and SLOs](docs/architecture/10_EXPLOITATION.md)
- [Operator console and workflows](docs/architecture/11_CONSOLE_OPERATEUR.md)
- [Interoperability and reference use cases](docs/architecture/12_INTEROPERABILITE_ET_CAS.md)
- [Multilingual architecture](docs/MULTILINGUE_ARCHITECTURE.md)
- [AI assistant instructions](AGENTS.md) · [Implementation status](docs/statut/ETAT_REALISATION.md)

## Building Konductor with AI

The [implementation kit](docs/implementation/00_START_HERE.md) translates the architecture into a comprehensive coding plan: 48 interdependent tickets, module structure, signatures, ABI schemas and state machines, tables and transactions, algorithms, fixtures, and qualification tests. Read [AGENTS.md](AGENTS.md), select the first eligible ticket from the [backlog](docs/implementation/tracking/BACKLOG.json), and update the [tracking state](docs/implementation/tracking/STATE.json) once actual evidence is available. The kit is the normative coding guide; the actual implementation and qualification state are recorded separately.

## Identity and Independence

Konductor draws inspiration from LangGraph, CrewAI, AG2, MetaGPT, Microsoft Agent Framework, Nexussy, SwarmCraft, and systems engineering principles. It defines its own contracts for missions, runs, workflows, states, tools, artifacts, and evidence. A model provider, connector, graph library, or third-party durable execution engine never holds authority over a mission.

Konductor can be integrated into kOA without replacing Orgo (business work), Interaction Kernel (interoperability), Konfid (security and authority), diK (lexicon and identities), or Spek (editorial production). Interactions are adaptable, versioned, and never implicitly authorized.

Inspirations and sources are documented in [ACKNOWLEDGEMENTS](ACKNOWLEDGEMENTS.md) and [Sources](docs/architecture/14_SOURCES.md). Earlier designs are preserved in [docs/historique](docs/historique/README.md).

[French README (v0.3 historical edition)](README.fr.md)
