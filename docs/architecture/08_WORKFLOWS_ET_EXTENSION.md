# 08 — Workflows, composition et extensions

## WorkflowSpec et validation à l'enregistrement

Un workflow est un graphe versionné déclaratif, une machine d'états et des contrats de tâches. Il possède entrée, sorties, StateSchema, nœuds, transitions, règles de terminaison, policies et profils d'exécution. Chaque nœud déclare kind, input/output contract, explicit read/write scopes, capability, seuils de risque, budget, deadline, retry class, failure route et obligations d'évidence.

| Kind | Fonction | Effet |
|---|---|---|
| deterministic | transformation pure, validation, calcul | aucun effet externe |
| model | appel au gateway et proposition | résultat enregistré ; export contrôlé |
| agent | épisode cognitif borné | intentions uniquement |
| tool | action via Hands | intent/receipt obligatoire |
| decision | transitions sur faits et règles | contrôle Kernel |
| approval | interrupt humain/policy | arrêt durable et reprise |
| fanout/fanin | tâches indépendantes | réservation atomique / merge explicite |
| subworkflow | invocation d'une capacité composée | sous-run borné et observable |
| evaluator | contrôles et verdict | évaluation sans permission d'outrepasser |
| finalizer | assembler résultats et preuves | état terminal après validation |

Enregistrement : valider schemas et références ; détecter nœuds orphelins, chemins sans issue, cycles sans borne, writers incompatibles, dépendances absentes, règles de finalisation, capability scopes et transitivité des obligations. Définir un graphe d'autorité, jamais une collection libre de prompts. Le compilateur produit WorkflowManifest immutable avec hash, révision, liste contrats/versions et preuve de validation. Une révision conserve compatibilité ou nouvelle majeure ; un run existant garde son pin.

## Deux graphes distincts

- **Control graph** : états et transitions déclarés ; cycles autorisés uniquement avec compteur/délai, route de sortie et budget.
- **Task DAG** : tâches et dépendances d'une révision du plan ; pas de cycle. Le planificateur peut proposer de nouvelles tâches, remplacer une tâche non démarrée ou créer une réparation explicite ; les tâches commitées ne sont pas effacées.

Fusion multi-worker : fan-in all_required par défaut ; quorum only si spécifié et aucun critère obligatoire masqué ; best_effort explicite avec résultats manquants visibles. Les écritures sont validées par channel et le reducer applique un ordre reproductible. Les artefacts concurrents ont versions distinctes, pas d'écrasement.

## Contrat d'agent et catalogues

AgentSpec identifie un agent par capability stable et version : rôle, description, inputs, output schema, model profiles autorisés, tool ACL, memory scope, context template, max attempts/fanout/depth, budgets, exigences d'évidence. L'agent n'a pas d'autorité parce que son nom contient « supervisor », « admin » ou « reviewer ».

CapabilityRegistry révèle uniquement les capacités compatibles avec le mandat. Workflow-as-capability annonce son interface, version, coût/latence estimés, risque et politique. Un sous-run reçoit son propre run ID, parent, TaskSpec, réservations, scope réduit et contrat de résultat ; ses outputs sont des refs inspectables. Un handoff propage preuve, état pertinent, limites, décisions et inconnues, et jamais toutes les conversations par défaut.

## Catalogue des patterns

| Pattern | Séquence | Critère d'activation |
|---|---|---|
| Direct | D0 validation ou D1 modèle puis vérification | tâche claire, indépendante |
| Router | admission → classif → route validée → finalisation | catégories ou spécialisations distinctes |
| Pipeline | étape A → B → C | dépendances stables |
| Parallel map/reduce | distribution → résultats → aggregation | indépendance et gain de délai |
| Planner / workers | plan typé → validation → sous-tâches → replan borné | sous-tâches inconnues a priori |
| Evaluator / optimizer | produire → évaluer → réparation ciblée | critères et gain observables |
| Debate borné | opinions structurées → arbitrage sur preuves | décisions avec hypothèses contradictoires |
| Saga | effets autorisés séquentiels → receipt / compensation | mutations externes multi-systèmes |
| Human collaboration | interruption → décision liée → reprise | information, jugement ou permission humaine |
| Software delivery | plan → worktrees isolés → tests → revue → fusion sérialisée | code avec périmètre et droits explicites |

Chaque pattern applique les mêmes contrats de preuve, état et effet. Le débat est un outil de découverte, pas preuve de vérité. L'agentivité ne donne pas de droit supplémentaire.

## Ports d'extension et compatibilité

| Port | Contrat imposé |
|---|---|
| StateStore | commit atomique, compare-and-swap, lecture par séquence, intégrité |
| Scheduler | lease, fence, quotas, ready set, annulation, échéance ; pas de commit indépendant |
| ArtifactStore | write-once/content hash, accès scope, version, GC journal-aware |
| ModelProvider | capabilities, request/result typés, usage, timeout, export policy |
| ToolAdapter | input/output, effect intent, idempotency, receipt/reconcile, sandbox |
| PolicyAuthority | décision authentifiée, scope, fraîcheur, référence à policy, refus si indéterminé |
| ApprovalAuthority | requête exacte, identité, décision, durée, quorum éventuel |
| MemoryIndex | filtres d'accès avant retrieval, version, purge de dérivés |
| EventRelay | livraison au moins une fois + cursor/dedup |
| IntegrationAdapter | mapping versionné source/cible, provenance, refus explicites |
| Evaluator | critères, données accessibles, verdict, evidence refs sans promotion implicite |

Extensions installées depuis catalogue approuvé, manifeste d'origine, version et hash, permissions de charge et dépendances explicites. Aucune découverte ou mise à jour automatique ne rend un plugin actif. Tests de contrat avant promotion, rollback et politique de dépréciation. L'extension ne reçoit pas d'accès direct au store critique, au vault ou au scheduler privilégié ; le runtime injecte seulement capacités minimales.

## Versionnement et distribution

Le bundle de workflow contient manifeste, références de schema/agents/outils/policies, configuration non secrète, golden vectors et critères de qualification. Les secrets restent dans le vault. Le registry publie les versions immuables après vérification d'intégrité et gate de promotion ; la désactivation bloque nouvelles admissions, la révocation de sécurité bloque aussi nouveaux effets des runs existants. Les workflows, agents et modèles peuvent être mis à jour indépendamment dans la mesure où le contrat de compatibilité reste satisfait.

Les tests d'un workflow combinent validation statique, exécution simulée, données adversariales, évaluations contrôlées et, si autorisé, connecteurs réels. La sandbox d'une expérimentation n'affecte ni catalogues actifs ni artefacts locked.
