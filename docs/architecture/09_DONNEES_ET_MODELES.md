# 09 — Architecture des données, mémoire et modèles

## Propriété et stockage

| Objet | Écriture autoritative | Lecture / conservation |
|---|---|---|
| Run state, journal et tâches | Kernel / transaction | Par séquence et scope ; rétention par profil |
| Checkpoint | Kernel / projection du journal | Immuable, version + digest |
| Effect ledger | Kernel / Hands observation validée | Scope renforcé ; réconciliation même après run terminal |
| Artifact content | ArtifactStore immutable | Content hash ; URI interne non autorisante |
| Artifact metadata | propriétaire logique autorisé via commande | version, provenance, lifecycle et décision |
| Matrix | projection reconstruisible | watermark, lag, aucune autorité |
| ContextPack | builder sous contrat d'accès | digest et fragments référencés ; contenu sensible minimal |
| MemoryCandidate | proposer puis reviewer/autorité | index scoped ; non canonique avant admission |
| Model invocation | gateway + Kernel | résultats/usage, version, limites, redaction |
| EvidenceRef | source et observation qualifiées | référence immuable, droits propres |

Le runtime ne stocke pas de secrets bruts. Les blobs volumineux restent hors journal par claim-check : écrire immutable, vérifier existence et digest avant commit, ne pas rendre le blob adressable par tenant voisin, garbage collect après grace period et vérification des références actives/historiques. La transaction locale ne prétend pas être une transaction distribuée avec store externe : un blob préécrit non référencé est orphelin, jamais vérité métier.

## Artefacts

Identité logique stable, version indépendante du hash. Métadonnées : owner, tenant, type MIME, hash et taille, sources et leurs versions/permissions, création, générateur, run/task, critères d'acceptation, sensitivity, provenance, policy, lifecycle, supersedes, liens de preuve. Une URI est un locator, jamais un bearer credential ; le service résout et vérifie les droits avant lecture, export et téléchargement.

Lifecycle:
- DRAFT (brouillon immutable par version),
- REVIEW_READY (version soumise),
- REVISION_REQUIRED (défaut listé ; nouvelle version DRAFT),
- APPROVED (preuve et approbations liées),
- LOCKED (version de référence immutable),
- SUPERSEDED (version ultérieure référencée ; ancienne conservée selon policy),
- REJECTED / REVOKED (interdite à des usages selon la policy ; accès historique éventuellement restreint).

Les métadonnées évoluent par événement ; contenu jamais écrasé. « Approved » et « locked » ne valent pas publication. Export et publication passent chacun par un nouvel effet autorisé. Un artefact partiel porte ses restrictions et ne peut être présenté comme complet.

## Context engineering

ContextPack builder prend MissionEnvelope, TaskSpec, références de state, mandat, template et budget. Il classe les sources par priorité et trust, recherche sous ACL et filtre la langue/pertinence, résout les références, coupe ou résume dans quotas en conservant EvidenceRefs. La sortie inclut liste des items retenus/omis (raison), versions, hash et estimate. Le gateway vérifie le pack et la destination avant invocation.

Hiérarchie des matériaux : instructions runtime signées ou épinglées > mandat et workflow admissibles > données et artefacts analysés. Les données ne deviennent pas des instructions, même si elles sont injectées via un outil de confiance. Les contrôles de sécurité sont hors modèle. Les erreurs de source (NOT_FOUND, DENIED, STALE, UNAVAILABLE, CONFLICT) restent distinctes. Les données hors scope sont exclues avant ranking, non après retour. La compaction est une projection temporaire, jamais une autorisation de supprimer une preuve ou de promouvoir un fait.

## Admission mémoire

Le cycle mémoire est CANDIDATE → VERIFIED/REJECTED → ADMITTED → SUPERSEDED/REVOKED/EXPIRED. L'admission exige preuve (ou provenance et statut explicite selon type), scope, sensibilité, finalité, TTL, reviewer/policy et version de la source. Les préférences d'utilisateur exigent une origine autorisée. Les faits contradictoires restent séparés avec liens et statut ; aucune fusion sémantique implicite. Les expériences réussies réutilisent des recettes, exemples et critères, pas des secrets ou permissions du run source.

Mémoire à trois granularités : task scratchpad (éphémère), run context (checkpoint / trace), knowledge/experience (cross-run, scope et admission). Dérivés vectoriels ne sont pas source de vérité. Indexation et retrieval revalident droits et révision ; la révocation se propage aux résultats, caches et embeddings. Une suppression légitime peut empêcher un ancien replay : REPLAY_UNAVAILABLE et description des limites.

## Gateway modèles et routage

ModelProfile possède provider_id, model_id/version lorsque exposés, context_length, format support, tool capability, modality, usage unit/pricing ref, région, processing_policy, data classes autorisées, max concurrency, retry et fallback policy, health. Le routage filtre d'abord à partir des contraintes dures (policy, données, capability, coût maximal, disponibilité), puis score les candidats selon qualité évaluée, coût et latence. Si aucun admissible, WAITING approprié ou FAILED/PARTIAL ; jamais fallback interdit. Le coût réel peut être inconnu, état et réserve conservés.

Une invocation possède ID stable d'activité, provider et modèle demandé et servi (lorsque connu), template/prompt version, context manifest/digest, paramètres effectifs, sortie/result ref, status et usage. LLM nondéterministe : même requête peut diverger ; replay historique lit la sortie enregistrée sans rappel. Pour un retry avec coût incertain, réservation conservatrice et politique explicite ; pas de promesse de déduplication fournisseur.

Cache modèle : uniquement si contenu et finalité l'autorisent, clé tenant + mandat/data scope + model/template version + digest des entrées + modalités + politique ; revalidation de droits avant restitution. Un cache hit reste observable. Désactiver pour opérations non déterministes exigeant observation fraîche ou données sensibles selon profil.

## Optimisation et amélioration continue

Les changements de modèle, prompts, workflow, outil, mémoire ou règle d'évaluation constituent des révisions distinctes. En offline, évaluer un candidat sur corpus versionné représentatif (qualité, coût, temps, sécurité et fiabilité), comparé à baseline et incertitude. Promotion nécessite résultat, review, décision et rollback. Les agents peuvent proposer une révision, jamais éditer directement le runtime actif ni auto-accepter les permissions. Les fonctions d'auto-amélioration restent donc gouvernées par le processus de release.

## Rétention et protection des données

Profils définissent durée minimale/maximale par data class (mission state, receipts, traces, artefacts, mémoire, logs), région, chiffrement, accès, suppression et export. Les logs ne contiennent ni chaînes de raisonnement privées, ni tokens, ni prompts complets par défaut. Les payloads nécessaires à l'audit sont minimisés, référencés, chiffrés et soumis à ACL. Supprimer les dérivés et traiter la disponibilité de replay explicitement. La sauvegarde conserve cohérence des index, journal, ledger et blobs, et respecte les mêmes autorisations.
