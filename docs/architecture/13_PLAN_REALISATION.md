# 13 — Plan de réalisation et qualification

Ce document est le plan de construction de la référence normative complète. Il n'altère pas les contrats du système et ne déclare pas de réalisation en cours. Voir [État de réalisation](../statut/ETAT_REALISATION.md) pour les preuves factuelles.

## Support opérationnel de codage

Utiliser le [kit de réalisation pour IA](../implementation/00_START_HERE.md), ses [48 tickets](../implementation/tracking/BACKLOG.json) et le [suivi](../implementation/tracking/STATE.json). Le profil de réalisation initial utilise Python et SQLite local ; PostgreSQL pour TEAM, sous qualification séparée. Ces choix sont des defaults documentés, pas une modification du noyau indépendant. Les phases ci-dessous cadrent les obligations; les tickets détaillent fichiers, interfaces, critères et preuves.

## Incréments et preuve exigée

| Phase | Livrables | Gate de sortie |
|---|---|---|
| P0 — Contrats | schémas machine, canonicalisation, enums, fixtures et golden vectors ; définition de modules et ports | revue cohérence complète, verrouillage versions et preuve des contracts |
| P1 — Kernel | moteur natif des transitions, store transactionnel, journal, scheduler, checkpoints, reducers, fake clock/model | Q01–Q06, Q23, Q25 et injection de pannes |
| P2 — Durabilité | interrupt/resume, replay/fork simulation, leases/fencing, budget, cancel, relay | Q07, Q09–Q12, Q19 ; aucune mutation pendant replay |
| P3 — Hands et autorité | tool registry, sandbox, IAM/policy ports, approval exact, ledger et faux effets idempotents | Q08, Q13–Q16, Q22 ; aucun dispatch interdit |
| P4 — Intelligence | ModelGateway, ContextPack, modes D0–D3, plan révisable, evaluator et réparation | Q18, Q24, baseline mesurée avec modèles admissibles |
| P5 — Pilote | audit documentaire, fan-out D4, handoffs, artifacts, console/CLI/API, trace | Q17, Q20–Q21 et corpus Q01–Q25, fonctionnement complet local |
| P6 — Extension | mémoire gouvernée, recettes, workflow registry/SDK, plugins, déploiement TEAM, isolation tenants | qualification extensions, purge, load, migration, recovery, tests UI |
| P7 — Intégrations | profils adoptés IK/Konfid/Orgo/diK/Spek selon mandat, MCP/A2A optionnels | Q26 par contrat ; vérification sous environnement autorisé |
| P8 — Exploitation complète | enterprise/cell si requis, SLO, tableaux, DR, CI/release, runbooks | campagnes indépendantes de conformité, charge, chaos et sécurité sous profil déclaré |

Chaque incrément conserve les précédents tests. Le noyau Konductor est autorité par conception ; la réalisation peut intégrer des bibliothèques spécialisées derrière ses ports après qualification. Aucun moteur tiers n'impose ses propres états publics ni permissions.

## Stratégie technique

1. Réalisation locale minimale à dépendances bornées. Choisir un langage et un stockage transactionnel adapté au poste de développement ; ce choix est un ADR d'implémentation, pas un changement des contrats. Une option locale simple est SQLite sous profil mono-opérateur, et PostgreSQL pour le profil partagé après qualification des transactions. Les bibliothèques de calcul, graphes, IO ou durable execution sont évaluées à partir des ports propres.
2. Simulateurs déterministes d'appels modèles, outils, horloge et pannes. Aucun modèle distant ni service externe nécessaire pour prouver le kernel.
3. Adapters réels uniquement après preuve de politique, isolation, budgets et ledger ; effectuer benchmarks sur le même corpus et versions.
4. Tests de compatibilité multi-langages si SDK additionnels, schémas et vecteurs partagés.
5. Vérifier version et preuve indépendante avant promotion de release.

Arborescence d'implémentation cible (des modules, pas des chemins existants) : contracts, protocol, kernel, workflow, agent, hands, memory/artifacts, adapters, operator, ops, tests/qualification. Séparer code de contrôle, providers, modèles/config, UI et stockage ; aucune boucle directe agent → store privilégié.

## Pilote vertical

Audit documentaire local du cas 1 : produire rapport structuré, vérification, formulaire d'approbation simulé et artefact immutable. Ajouter interruption forcée, reprise, replay et fork simulation. L'acceptation exige exact inventaire, sources vérifiables, aucun effet distant ni modification du snapshot, aucun succès sans preuve. Cette tranche permet la qualification avant l'exploitation de tâches plus risquées.

## Gates transversaux

- Aucune release n'est qualifiée sans préciser révisions, configuration, corpus, environnement, résultats et limites.
- Aucune opération réelle, production, publication, permission externe ni migration ne découle de cette documentation.
- Avant connecter un autre propriétaire, obtenir pin, profil contrat et autorité ; vérifier fixtures et interopérabilité indépendamment de l'architecture native.
- Les décisions d'implémentation (langage, base, fournisseur initial, SLO chiffrés, périmètre du profil) restent versionnées et qualifiées, mais ne rouvrent pas le choix du noyau propre.
