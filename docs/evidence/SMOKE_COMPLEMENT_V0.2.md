# Vérification ciblée du complément 0.2.0.dev0

Date locale : 2026-12-21. Python 3.12, SQLite, fake provider et outils simulés, trois documents synthétiques du module demo. Pas de campagne pytest ni Q01–Q40. L'objectif est uniquement de vérifier que les nouveaux chemins de code sont réellement raccordés au Kernel.

Compilation Python sans diagnostic et contrôle syntaxique JavaScript sans diagnostic. Dans un nouveau stockage de démonstration, exécution jusqu'au blocage/fin, avec décision simulée explicitement soumise lorsque nécessaire :

| Workflow | Dernier résultat observé | Séquence finale |
|---|---|---:|
| audit-docs-readonly (avec extension contrôlée du plan) | SUCCEEDED | 12 |
| audit-agent | SUCCEEDED | 10 |
| audit-conditional | SUCCEEDED | 12 |
| audit-map-reduce | SUCCEEDED | 15 |
| audit-human-review (après approbation humaine simulée) | SUCCEEDED | 15 |
| audit-delegated | SUCCEEDED | 13 |
| audit-docs (approbation d'export fictif) | SUCCEEDED | 18 |

La projection du premier événement de chacun des sept runs a été validée contre le schema RuntimeEvent. Au premier essai, DECISION/FANOUT échouaient car leurs canaux ne satisfaisaient pas le reducer ; le préfixe a été corrigé et les parcours retestés. Lors de la construction, aucune API distante, fournisseur IA réel, intégration owner, conteneur ou base PostgreSQL n'a été appelée. Le stockage de démonstration et les caches ne sont pas livrés.

Les tests pytest ajoutés sont préparés pour la suite et NON EXÉCUTÉS. Console : contrôle syntaxique seulement ; pas de test navigateur. Migrations sur anciennes données, crash/replay, quotas, accessibilité, sécurité, concurrence et production restent à qualifier.
