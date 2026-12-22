# 07 — Protocole, contrats et interfaces

**Normatif — v2.0.** Le protocole distingue commande, observation, transition commitée, projection et réponse de présentation. Il est indépendant du transport. Toute façade CLI, SDK, API ou connecteur passe par la même admission et la même médiation.

## Identité et représentation canonique

- Encodage UTF-8, identifiants opaques stables et non localisés, UUID ou identifiant globalement unique conforme au profil. L'identité d'objet est distincte de son contenu, de son hash, de son label et de son URI de stockage.
- Les objets persistés portent `schema_version` (major.minor), `type`, identifiant, scope de données issu du principal authentifié et révision lorsque versionnés. Les champs `?` des contrats sont optionnels. Les auteurs non privilégiés ne fournissent jamais tenant_id, principal authentifié, auth context, secret handle ni version de politique effective.
- Temps normalisé UTC (RFC 3339, précision définie dans le profil), durées entières en millisecondes, compteurs entiers non négatifs, montants dans unités atomiques de devise avec devise déclarée. Les quotas de tokens et coût estimé sont distingués de l'usage effectivement connu.
- Hash de contenu SHA-256 des octets exacts. Digest de contrat JSON calculé sur projection sémantique explicitement versionnée, sérialisée canoniquement (RFC 8785 JCS lorsque JSON), SHA-256 ; ni locale de rendu, ni timestamps d'interface, ni champs de transport non sémantiques. Documenter les champs inclus pour chaque digest.
- Ordre monotone de séquence à l'intérieur de chaque run ; pas d'ordre total implicite entre runs. Les liens parent/causal/trace relient les événements. Les streams peuvent être dupliqués ou retardés ; les clients dédupliquent par identifiant exact.
- États, codes d'erreur et noms machine sont en anglais. L'affichage français ou multilingue ne change jamais la valeur machine.

### Compatibilité

Version majeure incompatible, version mineure additive selon contrat explicite. Rejeter une version majeure inconnue. Les champs de commande fermés non déclarés sont refusés ; les extensions de métadonnées non autorisantes peuvent être logées dans un espace nommé et borné. Un consumer peut ignorer un événement informatif non connu, mais pas une transition indispensable à sa reconstruction : suspendre plutôt que deviner. Les évolutions de schema utilisent transformateurs versionnés et golden vectors ; les preuves historiques conservent le contenu original.

## Enveloppe d'admission

| Champ | Règle |
|---|---|
| command_id | unique par principal + tenant, identité de retry |
| schema_version, type | version et opération autorisée |
| target_ref? | mission/run/approval ou artefact ; scope vérifié |
| expected_sequence? | requis sur commande concurrente portant mutation d'un run existant ; conflit si stale |
| payload | contrat typé, taille maximale configurée ; pas d'autorité implicite |
| client_correlation_id? | corrélation opaque ; jamais auth |
| accepted_at | renseigné par runtime |
| principal_ref, tenant_scope | injectés par le runtime, origine authentifiée |

Déduplication atomique sur clé de commande et digest canonique de payload. Même clé, même digest : retourner le même acquittement/résultat déjà admissible (vérifier encore accès). Même clé, digest différent : CONFLICT. Ack indique accepted, rejected ou duplicate et référence de suivi, non succès du travail. Admission, réservation initiale et événement de création sont transactionnels.

### Commandes publiques

| Commande | Entrée métier | Transition / résultat |
|---|---|---|
| SubmitMission | workflow_ref ou capability demandée, goal, inputs, acceptance, locales, budget et deadline | nouveau run admis ou refus/clarification |
| InspectRun | run_ref, sélection de projection, watermark? | snapshot autorisé et lag |
| RequestPause | run_ref, motif | WAITING/pause quand frontière sûre ; pas d'arrêt fictif d'effet parti |
| ResumeRun | interrupt_ref + données requises, séquence attendue | READY si condition résolue et droits actuels |
| CancelRun | motif et run_ref | CANCEL_REQUESTED, arrêt des nouveaux dispatch |
| ResolveApproval | approval_ref, digest exact, décision et raison | décision vérifiée par autorité, pas d'effet direct |
| ForkSimulation | checkpoint_ref, modification bornée, profil simulator | nouveau run sandboxé avec lineage |
| ForkLive | checkpoint_ref, delta, nouveau mandat, nouvelle autorisation | nouveau run distinct, effets soumis au ledger |
| RerunMission | mission_ref ou nouvelle enveloppe | nouveau run ; pas de droits hérités automatiquement |
| ReconcileEffect | operation_id, observation vérifiable ou action autorisée de recherche | ledger mis à jour, résolution UNKNOWN si preuve suffisante |
| PromoteArtifact | artifact_ref, lifecycle attendu, preuve / décision | nouvelle transition de métadonnées autorisée, sans publier |
| RetrieveArtifact | artifact_ref versionnée | contenu filtré ou refus distinct |

Pause, reprise, approbation, annulation et fork ne sont pas des instructions de prompt. Une tâche bloquée porte un interrupt_id, raison, target, schema de réponse, échéance et policy_ref. Un interrupt résolu ne peut être consommé deux fois.

## Façade HTTP de référence

Transport HTTPS pour profil réseau ; toutes les références clients résolues après auth. Le serveur renvoie l'acquittement et une URL/identité de suivi plutôt que garder une connexion jusqu'à la fin.

| Méthode | Route v2 | Rôle |
|---|---|---|
| POST | /v2/runs | SubmitMission |
| GET | /v2/runs/{run_id} | InspectRun avec watermark |
| GET | /v2/runs/{run_id}/events?after=sequence | journal filtré/paginé |
| GET | /v2/runs/{run_id}/stream | flux SSE ou transport équivalent, curseur monotone |
| GET | /v2/runs/{run_id}/checkpoints | historique et lineage |
| POST | /v2/runs/{run_id}/commands | pause, resume, cancel |
| POST | /v2/runs/{run_id}/forks | fork simulation ou live |
| GET | /v2/runs/{run_id}/approvals | demandes visibles |
| POST | /v2/approvals/{approval_id}/decisions | ResolveApproval |
| GET | /v2/runs/{run_id}/effects | ledger filtré |
| POST | /v2/effects/{operation_id}/reconcile | réconciliation gouvernée |
| GET | /v2/artifacts/{artifact_id}/versions/{version} | résolution d'artefact |
| GET | /v2/workflows et /v2/capabilities | catalogue visible et versionné |

Chaque mutation exige clé de commande, auth et préconditions. HTTP 202 pour travail admis asynchrone ; 200 pour lecture/ack déjà résolu ; 400/422 contrat invalide ; 401 non authentifié ; 403 interdit (ou 404 uniforme lorsque révéler existence est sensible) ; 409 conflit/idempotence/séquence ; 429 quota/rate limit ; 503 dépendance d'autorité indisponible. Toute réponse d'erreur machine contient code stable, correlation_id, retryability, message localisable et détails filtrés ; jamais stack, secret ni contenu d'un tenant voisin.

Stream : reprise à partir du dernier curseur connu, événement terminal si visible ; si historique purgé, retourner CURSOR_EXPIRED et exiger snapshot actuel avec watermark. Tokens/aperçus de génération sont non autoritatifs et séparés des événements commités. Aucun endpoint de stream ne donne accès au raisonnement privé ou aux secrets.

## Événements de référence

| Catégorie | Exemples de types machine |
|---|---|
| Admission | RunAdmitted, RunDenied |
| Ordonnancement | TaskScheduled, AttemptStarted, AttemptExpired, BudgetReserved, BudgetSettled |
| Workflow | PlanAccepted, ProposalRejected, StateCommitted, CheckpointCreated |
| Modèle | ModelInvoked, ModelCompleted, ModelFailed, ModelUsageUncertain |
| Effet | EffectIntentRecorded, EffectDispatched, EffectObserved, EffectUnknown, EffectReconciled |
| Interrupt | InterruptOpened, ApprovalDecided, InterruptResolved, InterruptExpired |
| Continuité | RunPaused, RunResumed, RunForked, CancelRequested |
| Artefact / preuve | ArtifactVersionRegistered, ArtifactLifecycleChanged, VerdictRecorded, MemoryCandidateRecorded |
| Clôture | RunSucceeded, RunPartial, RunFailed, RunCancelled |

RuntimeEvent inclut run_id, event_id, causation_ref, sequence s'il appartient au journal, type/version, temps enregistré, références de payload et policy/trace selon nature. Les transitions d'autorité sont immuables. Les événements telemetry non durables sont distingués et n'entrent pas dans le rejeu. Outbox transfère les événements admissibles, journal reste autorité.

## SDK et CLI

Les SDK exposent les mêmes opérations typées que le protocole, et non des pointeurs vers la base interne. Le CLI de référence fournit conceptuellement `konductor run submit`, `run inspect`, `run events`, `run pause/resume/cancel`, `run replay/fork`, `approval list/decide`, `effect reconcile`, `artifact get`, `workflow validate` et `doctor`. Ces noms spécifient les surfaces cibles ; les paramètres sont dérivés des contrats machine. Un replay local ne dispense pas de l'ACL de lecture, ni un mode développeur des gates de transport et d'effet réel.
