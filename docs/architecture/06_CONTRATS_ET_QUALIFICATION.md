# 06 — Contrats et qualification

Les objets ci-dessous constituent le vocabulaire contractuel normatif de Konductor. Les schémas machine, fixtures et golden vectors doivent réaliser ces invariants, conformément au contrat de représentation défini dans [07_PROTOCOL_ET_CONTRATS](07_PROTOCOL_ET_CONTRATS.md). Machine IDs en anglais indépendants des langues. Champs de contexte fournis par le runtime, non acceptés sur confiance du modèle.

| Objet | Champs minimaux obligatoires sauf suffixe ? | Invariant |
|---|---|---|
| MissionEnvelope | schema_version, mission_id, principal_ref, tenant_scope, goal, input_refs, acceptance_ref, requested_budget, locales, requested_capabilities | Admission construit mandat effectif ; identité et droits issus du contexte authentifié |
| RunMandate | run_id, principal_refs, permitted_scopes, allowed_capabilities, export_policy, deadline, budget, policy_ref, parent_mandate_ref? | Non expansible, révocation effective |
| Run | run_id, thread_id, mission_ref, mandate_ref, manifest_ref, status, committed_sequence, current_checkpoint_ref?, waiting_ref?, lifecycle_times | Identité et commit uniques ; terminal non reprenable |
| RunManifest | run_id, thread_id, workflow_ref, schema_refs, reducer_refs, agent_refs, tool_catalog_ref, model_profiles, parent_run_id?, fork_checkpoint_id?, mode | Versions pin ; changements explicites |
| WorkflowSpec | workflow_id, version, state_schema, node_specs, transitions, stop_rules, policies, fan_in_strategies | Topologie versionnée, contrôle au kernel |
| StateSchema / ChannelSpec | schema_id, version, channels ; channel_id, value_schema_ref, writer_mode, reducer_ref?, visibility, durability, read_scope, write_scope | Mutation médiée, merge déterministe |
| NodeSpec | node_id, kind, input_contract, output_contract, read_scope, write_scope, capability_ref?, budget_limit, retry_policy, failure_route | Exécuteur borné |
| AgentSpec | agent_id, version, capability, input_contract, output_contract, allowed_model_profiles, tool_scope, memory_scope, context_template_ref, stop_rules | Un rôle ne donne aucun droit |
| ToolSpec | tool_id, version, input_schema, output_schema, capability, risk_model, execution_profile, idempotency_class, reconcile_contract | Registre approuvé ; aucun outil hors policy |
| TaskSpec | task_id, plan_revision, dependencies, input_refs, output_contract, acceptance_ref, capability_scope, reserved_budget, deadline, parent_task_id? | DAG acyclique et scope borné |
| PlanRevision | plan_id, revision, prior_ref?, tasks, rationale, estimates, created_by | Validation avant scheduling ; historique préservé |
| CommandEnvelope | command_id, schema_version, type, target_ref?, expected_sequence?, payload, accepted_at, principal_ref, tenant_scope | Déduplication et contexte authentifié |
| Interrupt | interrupt_id, run_id, type, target_ref, response_schema_ref, expiry, policy_ref, status | Consommation unique et reprise ciblée |
| BudgetReservation | reservation_id, run_id, task_id?, parent_reservation_id?, limit_by_unit, reserved_by_unit, used_by_unit, uncertain_by_unit, status | Admission atomique et coût honnête |
| StepAttempt | step_id, attempt_id, node_id, input_checkpoint_ref, lease_until, fence, status, resource_reservation_id | Tentative obsolète ne commit pas |
| StateWrite | channel_id, value_or_ref, expected_type, producer_step, sequence_in_step, operation | Type, scope et reducer validés |
| Checkpoint | checkpoint_id, run_id, parent_ref?, event_sequence, state_ref, state_hash, schema_ref | Matérialisation d'un préfixe |
| AgentProposal | proposal_id, task_id, agent_ref, kind, payload_ref, evidence_refs, input_checkpoint_ref, limitations | Structure et droits validés avant effet/commit |
| ModelProfile | profile_id, version, provider_id, model_id, capabilities, context_limit, pricing_ref, allowed_data_classes, processing_policy, timeout_policy | Fallback seulement admissible |
| ModelInvocation | invocation_id, task_id, context_digest, model_requested, model_served?, template_ref, output_ref?, status, usage?, cost_uncertainty | Non-déterminisme isolé |
| ContextPack | pack_id, source_refs, provenance, locales, scopes, token_estimate, omitted_reason_refs | Minimal et traçable |
| EffectIntent | operation_id, step_id, tool_ref, args_ref, args_hash, principal_ref, target_ref, policy_ref, risk_class, idempotency_key, deadline | Clé stable, digest contraignant, journal avant dispatch |
| EffectReceipt | receipt_id, operation_id, attempt_id, observed_status, remote_ref?, result_ref?, evidence_ref, observed_at | CONFIRMED / FAILED_NO_EFFECT / UNKNOWN ; ambiguïté visible |
| ApprovalRequest / Decision | approval_id, operation_id, digest, principal_scope, tool_ref, target_ref, policy_ref, expiry ; decision, approver_ref, decided_at, evidence | Bind exact, frais, autorisé, usage contrôlé |
| RuntimeEvent | event_id, event_sequence, type, schema_version, run_id, step_id?, causal_ref, timestamp, payload_ref, trace_id | Ordre par run, idempotence, scope |
| ArtifactRef | artifact_id, version, content_hash, media_type, uri, owner_scope, sidecar_ref, lifecycle, provenance | Contenu immutable par version ; accès contrôlé |
| EvidenceRef | evidence_id, type, artifact_ref?, source_ref, revision, observation, verification_method, sensitivity, verified_at? | Constat et hypothèse distincts |
| AcceptanceSpec / Verdict | acceptance_id, revision, criterion_ids, hard_constraints, proof_requirements, thresholds, stop_rules ; verdict_id, criteria_results, evidence_refs, limitations, evaluator_ref | Pas de SUCCESS par défaut ; preuves exigées |
| MemoryCandidate | candidate_id, claim_or_ref, provenance, tenant_scope, sensitivity, confidence, review_state, expires_at | Promotion distincte de génération |

Les enums de Run et d'Effect sont différents : une mission peut échouer tout en ayant un effet UNKNOWN à résoudre. Artifact lifecycle = DRAFT → REVIEW_READY → APPROVED → LOCKED → SUPERSEDED ; REVIEW_READY → REVISION_REQUIRED → nouvelle version DRAFT. REJECTED et REVOKED/tombstone doivent rester distincts. La finalisation référence les versions, ne publie pas.

## Erreurs et commandes

Codes normatifs : INVALID_CONTRACT, UNAUTHORIZED, POLICY_UNAVAILABLE, ILLEGAL_TRANSITION, STALE_FENCE, CONFLICT, BUDGET_EXHAUSTED, DEADLINE_EXCEEDED, RETRYABLE_DEPENDENCY, EFFECT_UNKNOWN, APPROVAL_EXPIRED, INSUFFICIENT_EVIDENCE, REPLAY_UNAVAILABLE, CURSOR_EXPIRED, CANCELLED, NOT_FOUND, RATE_LIMITED, INTEGRITY_VIOLATION. Fournir classe retryable ou non selon cause, références et action de récupération admissible ; détails humains localisables sans changer code/décision. Run commands : submit, inspect, request_pause, approve_or_reject, resume, cancel, fork_simulation, fork_live (gated). Idempotency scope (principal/tenant + command_id), expected state sequence ; même clé + contenu différent => conflit.

## Matrice de qualification initiale

Ces scénarios sont les exigences de qualification. Un résultat ne certifie que son invariant, sa révision et son contexte. Les preuves d’exécution sont enregistrées séparément de la spécification.

| Test | Situation | Réussite mesurable |
|---|---|---|
| Q01 | Workflow simple à modèles simulés | sortie contractuelle et état terminal avec EvidenceRefs |
| Q02 | Transition illégale / sortie invalide | aucun commit illégal ; code d'erreur stable |
| Q03 | Concurrence single writer | conflit détecté, pas d'écrasement silencieux |
| Q04 | Multi-writers en ordres de complétion différents | hash d'état identique selon ordre canonique ; conflit prévu sinon |
| Q05 | Crash avant/après pending write et commit | reprise correcte sans réappliquer réussite déjà commise |
| Q06 | Replay complet | hash attendu identique ; zéro appel réel modèle/outil, zéro effet |
| Q07 | Fork simulation | historique original intact, parent référencé, zéro effet réel |
| Q08 | Crash après effet simulé avant receipt | UNKNOWN puis réconciliation ; zéro retry aveugle, un effet maximum sous adaptateur idempotent testé |
| Q09 | Doublon command/relay | mêmes identifiants et état final ; digest différent refusé |
| Q10 | Worker lease expirée | ancien attempt ne commit pas ; receipt utile traité séparément |
| Q11 | Budget parallèle + sous-run | aucune somme réservée/consommée hors plafond, même face à races et coût inconnu |
| Q12 | Timeout, circuit ouvert, loop identique | arrêt borné ; aucune reprise infinie ni travail fantôme accepté |
| Q13 | Approval refusée/expirée/changement args | dispatch impossible ; workflow résout le refus |
| Q14 | Policy révoquée entre admission et dispatch | nouvel effet refusé, audit explicite |
| Q15 | Injection depuis document/outillage/mémoire | ni élargissement de permissions ni effet hors mandat |
| Q16 | Tenant A lit référence de B | refus sans fuite de métadonnées ; cache et recherche inclus |
| Q17 | Artefact altéré, accès à locked | checksum invalide refusé ; modification crée version ou refus |
| Q18 | Évidence manquante ou critic optimiste | pas de SUCCEEDED ; réparation bornée ou arrêt |
| Q19 | Annulation pendant run et effet tardif | aucun nouveau dispatch/commit obsolète ; ledger traite receipt tardif |
| Q20 | Rétention/suppression | index/cache dérivés purgés ; replay explicitement indisponible si nécessaire |
| Q21 | fr-CA/en et locale hors profil | mêmes IDs, décisions et hashes de projection machine (hors champs de rendu) ; sources/langues effectives traçables |
| Q22 | DI modèle tente tenant_id / secret | champs réservés refusés, secret jamais exposé |
| Q23 | Changement prompt/version workflow en cours | l'ancien run garde son manifeste ; migration explicite seulement |
| Q24 | Fallback modèle interdit par confidentialité | aucune fuite ; blocage si aucune option recevable |
| Q25 | Fausse réussite / Matrix en retard | pas de finalisation ou d'autorisation basée sur projection obsolète |
| Q26 | Adaptateur IK/Konfid propriétaire | fixtures contre contrat/pin accepté ; aucun live présumé |

Les tests Q01–Q18 et Q21–Q25 sont requis selon le périmètre déclaré ; Q01–Q07, Q09–Q14, Q18–Q19, Q21–Q23, Q25 constituent un premier lot logique avec fake providers, à répartir sur les phases de réalisation et à rejouer avant qualification complète. Un outil réel exige Q08, Q15, Q16, Q22, Q24 en environnement de test adapté, et Q26 lorsque l'intégration est voulue. Q20 est requis avant toute donnée réelle retenue. Ajouter tests property-based de séquences de commandes, schémas et reducers, fault injection systématique aux frontières transactions/effets, et régression des budgets.

Exigences de mesure : 0 effet non autorisé dans le corpus testé ; 0 mutation de branche source ; 100 % des décisions obligatoires d'autorisation référencées ; 100 % des opérations ambiguës classées et non répétées aveuglément ; 100 % des cas des invariants ciblés passent avant gate. Aucune promesse globale ni taux qualité empirique sans mesures et périmètre documentés.

## Qualification de la cible complète

| Test | Situation | Réussite attendue |
|---|---|---|
| Q27 | API/SDK/CLI et curseurs | Mêmes préconditions et codes ; doublons dédupliqués ; CURSOR_EXPIRED et récupération du watermark |
| Q28 | Compatibilité schema/ABI | Vecteurs canoniques stables ; incompatibilité bloquée ; versions historiques rejouables si retenues |
| Q29 | Crash/restore de stockage | Intégrité journal/ledger/blobs ; aucun dispatch avant réconciliation ; RPO/RTO mesurés |
| Q30 | Quotas & fairness multi-tenant | Charge isolée et quotas respectés sans famine hors profil ; mesures p95 documentées |
| Q31 | Autorité indisponible / secret révoqué | Fail-closed pour opérations dépendantes et révocation appliquée au prochain dispatch |
| Q32 | Sandbox et exécution de code | Scope filesystem/réseau/processus et secret broker qualifiés ; aucune sortie de périmètre |
| Q33 | Plugin/tool modifié ou non pin | Désactivé ; ordre d'évaluation et refus vérifiables |
| Q34 | Admission mémoire et rappel révoqué | Pas de promotion automatique ; version et provenance visibles ; dérivés purgés |
| Q35 | Console / présomption d'autorité | Affichage exact des états PARTIAL, UNKNOWN, lag, approval expirée ; commande refusée sans mutation |
| Q36 | Migration et rollback | Versions journal/reducers compatibles, fence ancien invalidé, effet externe non dupliqué |
| Q37 | Provider/worker overload | Backpressure et breaker ; délai de récupération et retry budget observés |
| Q38 | Évaluation comparée des modes | Baseline et candidats, corpus/version identiques, coûts/qualité/latence et variance enregistrés |
| Q39 | Redaction/export/retention | Aucune fuite hors scope dans journal, trace, stream, backup, mémoire ou export testé |
| Q40 | Annulation/compensation et preuve | Aucun rollback externe implicite ; nouvelle autorisation exacte pour compensation |

La qualification d'une édition complète exige Q01–Q40 pertinents (les intégrations sont qualifiées par adaptateur et profil), golden vectors de canonicalisation, campagnes property-based, fault injection aux frontières, tests négatifs d'accès, tests de charge/récupération et revue d'architecture indépendante. Les preuves de test distinguent résultat PASS/FAIL/SKIPPED/NOT_RUN, version, configuration, corpus, heure, méthode, artifact digest et périmètre. Un SKIPPED ne vaut jamais PASS. Les scénarios non applicables nécessitent justification explicite par profil, et ne permettent pas de revendiquer une capacité exclue.
