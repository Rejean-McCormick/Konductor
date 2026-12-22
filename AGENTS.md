# Consignes agents — Konductor

**Autorité documentaire :** [Référence normative v2.0](docs/architecture/00_REFERENCE.md) ; [Architecture multilingue](docs/MULTILINGUE_ARCHITECTURE.md) pour toutes les dimensions linguistiques. Les contrats, profils, locks, politiques et décisions propriétaires applicables prévalent. Les documents historiques sont informatifs.

## Instructions de construction IA

Le [kit d’implémentation IA](docs/implementation/00_START_HERE.md) est le parcours de codage de référence. Il couvre les 48 tickets K001–K048, les contrats ABI, les signatures de ports, les transactions, les algorithmes, les tests Q01–Q40 et la reprise intersession.

- Lire [BACKLOG.json](docs/implementation/tracking/BACKLOG.json) et [STATE.json](docs/implementation/tracking/STATE.json), choisir la première tâche dont les dépendances sont prouvées dans le checkout. Si l'utilisateur demande de coder, mettre en œuvre en cohérence avec son mandat, par lots testables.
- Respecter [le protocole de travail IA](docs/implementation/10_PROTOCOLE_TRAVAIL_IA.md) : tests réels, preuve, update du suivi, prochain pas, aucun statut inventé.
- Le profil de référence fixe Python 3.12, SQLite local, PostgreSQL partagé comme défauts réversibles de réalisation. Les schemas et les examples ne sont pas le runtime.
- Les opérations live, permissions, publication, déploiement et migration destructive exigent une autorité distincte. Utiliser local-sim et fixtures synthétiques par défaut.

## Démarrage

1. Lire [docs/ai/INDEX.md](docs/ai/INDEX.md) et [docs/ai/AI_CONTEXT.md](docs/ai/AI_CONTEXT.md), puis la référence normative.
2. Identifier la catégorie de travail : architecture, contrat, implémentation, preuve, opération ou artefact. Vérifier l'état réellement présent du checkout et [l'état de réalisation](docs/statut/ETAT_REALISATION.md).
3. Si implémentation, respecter les versions, owners, ports, invariants et scénarios de qualification applicables ; modifier la référence seulement par décision versionnée.
4. Les agents proposent ; le kernel commite ; un effet externe passe par la médiation et ne se répète jamais aveuglément après un résultat incertain.
5. En dehors d'un mandat explicitement autorisé, ne lancer ni effet distant, ni publication, ni migration, ni promotion de preuve ou de mémoire canonique. Ne contourner ni policy, ni gate, ni sandbox.
6. Tout état revendiqué est lié à révision et preuve observée. Ne pas fabriquer exécutables, schémas supposés présents, tests réussis, rapports RepoSurveyor ou statut de maturité. Ne pas confondre spécification cible et réalisation.
7. Le Framework Kristal reste facultatif sauf contrat explicitement adopté ; le multilinguisme n'est ni une permission ni une traduction d'identité.

La logique d'exécution demeure propre à Konductor ; les frameworks et fournisseurs sont des composants adaptables derrière des contrats natifs.
