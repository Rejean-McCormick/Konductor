# Navigation IA — Konductor

Point d'entrée : [Référence v2.0](../architecture/00_REFERENCE.md). Le corpus décrit le système cible achevé. Vérifier séparément [l'état réel du dépôt](../statut/ETAT_REALISATION.md).

| Task | Lire en priorité |
|---|---|
| Compréhension de la mission/architecture | [README](../../README.md), [Décisions](../architecture/01_DECISIONS_ARCHITECTURE.md), [Architecture](../architecture/02_ARCHITECTURE.md) |
| Kernel, transitions, budgets, effets, replay | [Runtime](../architecture/03_RUNTIME_DURABLE.md), [Contrats](../architecture/06_CONTRATS_ET_QUALIFICATION.md) |
| Agents, modèles, planning, QA | [Agentivité](../architecture/04_AGENTIVITE_ET_QUALITE.md), [Workflows](../architecture/08_WORKFLOWS_ET_EXTENSION.md), [Données/modèles](../architecture/09_DONNEES_ET_MODELES.md) |
| Autorité, outils, integrations | [Sécurité](../architecture/05_SECURITE_ET_ECOSYSTEME.md), [Interopérabilité](../architecture/12_INTEROPERABILITE_ET_CAS.md) |
| Protocoles, schemas, SDK, console | [Protocol](../architecture/07_PROTOCOL_ET_CONTRATS.md), [Console](../architecture/11_CONSOLE_OPERATEUR.md) |
| Exploitation, vérification, implémentation | [Exploitation](../architecture/10_EXPLOITATION.md), [Qualification](../architecture/06_CONTRATS_ET_QUALIFICATION.md), [Plan](../architecture/13_PLAN_REALISATION.md) |
| Langues et identité | [Architecture multilingue](../MULTILINGUE_ARCHITECTURE.md), [Travaux multilingues](../CODE_A_METTRE_A_JOUR_MULTILINGUE.md) |

Lire [AI_CONTEXT](AI_CONTEXT.md) avant toute modification. Sources historiques : [historique](../historique/README.md) et [source register](../architecture/14_SOURCES.md). Elles ne sont pas des instructions d'exécution ni des contrats concurrents.

## Construire le code

Lire d’abord [Kit de développement IA](../implementation/00_START_HERE.md), puis [backlog](../implementation/03_BACKLOG.md) et [STATE](../implementation/tracking/STATE.json).
- [Profil](../implementation/01_PROFIL_TECHNIQUE.md), [arborescence](../implementation/02_STRUCTURE_CODE.md), [ABI](../implementation/04_ABI_ET_CONTRATS.md).
- [Stockage](../implementation/05_STOCKAGE_TRANSACTIONS.md) et [algorithmes Kernel/Hands](../implementation/06_ALGORITHMES.md).
- [Agentivité](../implementation/07_AGENTIVITE_IMPLEMENTATION.md), [interfaces](../implementation/08_INTERFACES_INTEGRATIONS.md), [tests](../implementation/09_TESTS_PREUVES.md).
- [Protocole IA](../implementation/10_PROTOCOLE_TRAVAIL_IA.md), [pilote](../implementation/11_PILOTE.md), [production](../implementation/12_PRODUCTION.md).

Les nouveaux assistants reprennent un ticket à partir de la révision et des preuves réelles. Les chemins cibles sont une spécification, pas une liste de code déjà présent.
