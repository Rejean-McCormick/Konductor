# Kit d'implémentation IA — Konductor v2.0

**Référence de développement 2.0-dev-docs, 21 décembre 2026.** Ce dossier transforme la référence du système achevé en instructions exécutables par un développeur humain ou IA. Il ne contient pas le runtime : il spécifie comment le construire, vérifier chaque incrément et reprendre sans perdre d'information.

## Parcours obligatoire

1. Lire [AGENTS.md](../../AGENTS.md) et la [référence d'architecture](../architecture/00_REFERENCE.md).
2. Inspecter le véritable checkout, l'état Git, le langage/outillage effectivement présents et [l'état de réalisation](../statut/ETAT_REALISATION.md). Ne pas écraser des modifications utilisateur ni inférer un état du code à partir de la doc.
3. Lire [Profil technique](01_PROFIL_TECHNIQUE.md), [Structure et dépendances](02_STRUCTURE_CODE.md), [Backlog](03_BACKLOG.md) et [suivi machine](tracking/STATE.json).
4. Choisir la première tâche dont toutes les dépendances sont prouvées DONE dans la révision de travail. Lire ses documents et ses critères.
5. Implémenter une tranche exécutable, tests d'abord ou avec l'implémentation, en respectant les interfaces. Exécuter les vérifications locales et les régressions pertinentes.
6. Mettre à jour le statut, preuves, fichiers et prochain pas ; finir la tâche avant d'en commencer d'autres sauf dépendance réelle. Poursuivre tant que le mandat couvre le travail et que le prochain lot est admissible.

## Sources de vérité pour construire

| Document | Utilité pour l'IA |
|---|---|
| [01 — Profil technique](01_PROFIL_TECHNIQUE.md) | stack de référence, commandes, conventions, environnement sûr |
| [02 — Structure du code](02_STRUCTURE_CODE.md) | arborescence cible, owner modules, règles d'import |
| [03 — Backlog](03_BACKLOG.md) | lots et tâches ordonnées, gates |
| [04 — ABI et contrats](04_ABI_ET_CONTRATS.md) | schemas, interfaces et règles sémantiques |
| [05 — Stockage et transactions](05_STOCKAGE_TRANSACTIONS.md) | tables, indexes, transactions, migrations |
| [06 — Algorithmes Kernel/Hands](06_ALGORITHMES.md) | pseudocode, effets, scheduling et frontières de panne |
| [07 — Intelligence et données](07_AGENTIVITE_IMPLEMENTATION.md) | gateway, plans, contexte, évaluateurs et mémoire |
| [08 — Interfaces et intégrations](08_INTERFACES_INTEGRATIONS.md) | API/CLI/SDK, console et adaptateurs |
| [09 — Tests et preuves](09_TESTS_PREUVES.md) | suites, Q01–Q40, fault injection, CI |
| [10 — Protocole de travail IA](10_PROTOCOLE_TRAVAIL_IA.md) | contrats de session, reprise, DoD, sécurité |
| [11 — Recette du pilote](11_PILOTE.md) | scénario complet reproductible sans effet externe |
| [12 — Production et exploitation](12_PRODUCTION.md) | progression TEAM/ENTERPRISE/CELL, migration et release |

Machine-readable:
- [BACKLOG.json](tracking/BACKLOG.json) : tâches, prérequis, owners, livrables, références, tests, critères.
- [STATE.json](tracking/STATE.json) : état initial de réalisation ; à maintenir sur le checkout, pas preuve autonome.
- [Schemas ABI](contracts/KONDUCTOR_ABI.schema.json), [machine d'états](contracts/TRANSITIONS.json), [mapper Q](tracking/QUALIFICATION_MAP.json), [fixtures](fixtures/README.md) : contrat documentaire pour le code et TCK.

## Autorité

La référence d'architecture et le contrat multilingue prévalent. Le kit fixe une réalisation de référence **réversible** (profil Python/SQLite local, PostgreSQL partagé) ; la logique reste propriétaire Konductor. Si le dépôt contient déjà un choix de stack explicite et justifié, enregistrer l'écart et adapter le profil sans créer un deuxième runtime. Les schémas ABI sont des contrats structuraux ; les gardes, ACL, invariants transactionnels et règles de vérification ne sont pas exprimables uniquement en JSON Schema.

Les permissions d'un environnement, gates utilisateur et politiques propriétaires ne sont jamais remplacés par ces instructions. Le mandat de coder n'autorise pas un push, une publication, un déploiement, un service distant, une migration destructive ni l'exposition d'un secret.

Commencer par K001 puis le chemin critique. Suivre les dépendances plutôt que la taille des lots ; si un test échoue ou une décision indispensable manque, mettre BLOCKED avec preuve et continuer seulement sur une tâche indépendante admissible.

## Handoff V0.3

Lire [la matrice des 27 compléments](COMPLEMENTS_V0.3.md) avant tout nouveau travail. Les preuves V0.2 ne qualifient pas V0.3. Prochaine étape : qualification locale et correction systématique, sans activer les profils externes.
