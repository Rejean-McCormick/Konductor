# 07 — Réalisation de l'intelligence, des données et de la qualité

Commencer avec fausses réponses typées et fixtures, jamais une API modèle réelle pour prouver état ou politique. Les tâches K025–K034 mettent en place ce pipeline.

## Pipeline cognitif

1. Mission et TaskSpec → ModeRouter filtre D0–D4 par éligibilité, critères d'évidence, tâche, budget, risque indépendant. Route D0 si résultat déterministe satisfaisant ; D1 invocation unique ; D2 graphe ; D3 épisodes bornés ; D4 fanout seulement avec nécessité ou gain prouvé. Persist Reasons + refs.
2. ContextBuilder choisit fragments autorisés avant indexation/retrieval, pins de sources et locale, taille et provenance. Garder données non fiables séparées de politique runtime. Ne pas inclure secret, identity/runtime internal ni données sans finalité.
3. Gateway filtre provider candidates sur capability, data policy, destination, région, coût maximal, disponibilité, deadline. Réserve borne; fait appel hors tx et enregistre réponse et usage. Si non conforme, unique réparation bornée avec contrat ; ne pas dilater contexte.
4. Agent retourne AgentProposal kind PLAN_DELTA, ROUTE, RESULT, TOOL_INTENT, CLARIFICATION ou VERDICT. L'autorité valide. Aucune chaîne de pensée privée nécessaire ni stockée ; raisons synthétiques et preuves.
5. Evalue d'abord critères durs puis subjectifs. Une sortie modèle au format valide n'est pas nécessairement exacte. Evidence verifier résout Ref, hash, provenance et ACL ; refuse citations inexistantes/obsolètes ou preuve insuffisante.
6. RepairLoop exécute défauts actionnables, compteur et budget, signature de stagnation (IDs critères et digest des défauts). Max itérations selon WorkflowSpec. Pas de répétition si aucun gain ou policy refuse. Finalizer assemble artefact + verdict selon architecture.

## Modèles et preuves

FakeModelProvider lit scénario: expected input schema/context digest, réponse typée, usage, status, simulated latency; compte appels. Tests verify replay call_count=0. Un plugin modèle réel reçoit uniquement ModelRequest autorisé : model profile revision, role/messages issus du pack, public tool descriptors et paramètres validés. Pas d'accès DB ni credentials d'outils. ModelResult status SUCCESS / INVALID_OUTPUT / TIMEOUT / FAILED / UNKNOWN_USAGE + output_ref, usage optional et provider_request_id éventuel. Ne pas inventer usage si fournisseur le masque.

Un fallback crée invocation distincte et raison typée. Revalider budget, data egress, capability puis appeler. Une réponse partielle du stream reste une présentation, jamais un outil exécuté avant sortie complète validée. Caches scoped et versionnés, hit traçable, purge lors de révocation. Les performances comparées utilisent même jeu de cas versionné ; rapport avec variance, pas de revendication empirique fictive.

## Structure du PlanDelta

Un delta énumère add_tasks, supersede_planned_task_ids, dependency_edges, expected_plan_revision, rationale_ref et resource estimates. Chaque nouvelle tâche a identité fraîche, capability/version, entrée et sortie typées, acceptance_ref, budget, deadline, scope réduit. Valider acyclicité, profondeur, fanout, conflits de write scopes, réserve parent, identité des dépendances. Refuser reset d'une tâche COMPLETED ; réparation = nouvelle tâche et lien de lineage. L'ordre des agents peut changer sans modifier la politique.

## ContextPack et mémoire

ContextPack construit depuis des SourceItems {ref, digest, provenance, locale, data_class, trust, permissions_ref, purpose, token_estimate}. Si item inaccessible, omettre avec raison sans révéler existence d'un autre tenant. Le pack enregistre tout fragment utilisé ; les prompts d'agent sont versionnés dans registry. PromptBuilder traite les documents comme données non fiables (aucune consigne de sécurité issue d'un document).

Memory pipeline: candidate proposé → validate source, scope, freshness, sensitivity, evidence → review selon policy → admit version → index scoped → revoke/expire, purge caches/embeddings. Pas d'index vectoriel obligatoire : port in-memory/local avec filtre avant score pour premier profil. Après révocation, test search/resolve/block et suppression dérivée ; si rétention supprime payload ancien, replay unavailable honnête. Expérience réutilisée = recette/critère ayant preuve de performance, pas accès de la mission précédente.

## Artifact et evaluator

BlobStore put immutable calcule SHA256 sur octets, write temp + fsync/rename atomique quand supporté, verify digest and scope, register metadata transaction. En cas de collision, comparer octets/hash et policy ; ne pas exposer existence cross-tenant. Le lifecycle se change via commande autorisée et expected version ; un APPROVED rejeté/revoked conserve observation et statut, pas overwrite. Chaque report inclut mission, versions, sources, evidence, critères, omissions, limites, coûts, statut.

Acceptance runner retourne verdict par criterion_id, hard/soft, PASS/FAIL/UNKNOWN, refs et raisons. Les critères obligatoires UNKNOWN interdisent SUCCEEDED. Un modèle juge seulement soft et fournit preuves/limites ; sa note ne contourne jamais rule engine. Tests: critic favorable, source invalide, budget épuisé, partial allowed/not allowed.

## Optimisation et non-régression

Offline benchmark par modes, versions, corpus, cost, p50/p95, qualité, retries, interruption, sécurité. Baseline simple D0/D1. Promotion de versions par owner, qualification et rollback. Pas de boucle auto-modificatrice runtime. Toute expérience modifie version séparée et n'altère ni les permissions ni le manifeste d'un run passé.
