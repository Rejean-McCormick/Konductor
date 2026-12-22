# 04 — ABI et contrats de modules

Les [schemas JSON](contracts/KONDUCTOR_ABI.schema.json) sont le point de départ de la distribution machine. Ne pas dériver deux définitions autonomes : générer ou adapter typed models depuis la référence, tenir un test de parité, publier schemas exacts sous contracts/ avec version et hash. Le fichier est documentaire et ne prouve aucune implémentation. Les validations sémantiques restent obligatoires.

## Convention de référence

Ref = kind + id + version + digest éventuel. Un UUID ou ID opaque n'autorise aucune lecture ; toujours vérifier tenant/scope, nature et version, hash si disponible. Un Ref de contrat pin une version concrète. Ref de donnée immutable est résolu au moment de l'utilisation et validé ; jamais d'URI arbitraire avec bearer. Les références de secrets sont des types réservés runtime.

Types numériques : int non négatif dans plage sûre JSON (0 à 2^53−1), argent micros en devise déclarée, UTC strict Z. BudgetVector strict, unités explicites (profil impose toutes valeurs pertinentes ; zéro = pas d'autorisation, pas infini). Référence de deadline et horloge injectable. Pas de champs de provenance ou de principal présentés par l'appelant comme authentifiés : ClientCommand distinct de CommandEnvelope. Les payloads discriminés sont validés selon la commande et le type enregistré, même lorsque la structure externe utilise un Ref ou object encodé.

## Signatures cibles (pseudocode, pas code existant)

| Port/service | Opérations | Préconditions / retour |
|---|---|---|
| Clock | now_utc(), monotonic_ms() | fake clock contrôlée ; temps enregistré dans événements |
| IdFactory | new(kind) | identité unique prod, déterministe tests |
| PolicyAuthority | decide(PrincipalContext, ActionRequest) -> PolicyDecision | décision ALLOW/DENY/INDETERMINATE + policy revision, expiry, scope; deny défaut |
| ApprovalAuthority | request(Request), verify(DecisionRef, IntentDigest, PrincipalContext) -> Decision | lien exact, authenticité, fraîcheur, droits reviewer |
| StateStore | transaction() -> Tx; load_run(scope,id); read_journal(scope,id,after,limit) | Tx seul canal d'écriture ; read ACL via service/port scoped |
| Tx | lock_run(scope,id), get_seq(), compare_and_set(), append_events(), save_checkpoint(), record_outbox(), settle_budget(), persist_pending(), save_ledger(), save_command_ack() | réussite atomique ou rollback complet ; aucun appel externe dans Tx |
| Scheduler | claim_ready(scope,worker,now,limit) -> AttemptLease[]; renew(lease), expire_due(), release() | réservation/lease/fence en transaction ; stale refuse |
| Kernel | submit(ClientCommand, PrincipalContext), command(...), tick(), commit_step(AttemptResult), inspect(...), replay(...), fork(...) | toujours passer validation/type/mandat ; errors typed |
| ReducerRegistry | resolve(ref), reduce(current, ordered_writes) -> value | pure, version pin, pas d'I/O aucune time/random |
| WorkflowCompiler | validate(WorkflowSpec, registry) -> Manifest or diagnostics | schema, edges, cycles bornés, caps, writers, stop rules |
| Planner | validate_delta(run_snapshot, PlanDelta) -> PlanRevision | DAG et fanout/profundity, scope/budget/versions |
| NodeExecutor | execute(StepInput) -> AttemptResult | read snapshot ; emits StateWrites/AgentProposals/EffectIntents; aucun commit direct |
| ModelProvider | invoke(ModelRequest, AllowedExportContext) -> ModelResult; health() | bounded timeout, status/usage, IDs du provider si disponibles |
| ModelGateway | choose(profile_candidates, pack, mandate, budget), invoke(...) | filtre policy/export → réserve → call outside tx → record |
| ContextBuilder | build(TaskSpec, SnapshotRef, context_policy,budget) -> ContextPack | ACL avant retrieval et avant export ; pack minimal |
| ToolAdapter | describe() -> ToolSpec; execute(EffectRequest) -> EffectReceipt; reconcile(QueryRequest) -> EffectReceipt | execute avec clé stable, scope et secret handles brokerés ; reconcile jamais requête mutatrice implicite |
| Hands | prepare(intent), authorize(intent), dispatch(operation_id), observe(receipt), reconcile(operation_id) | ledger durable et CAS ; pas de retry UNKNOWN sans règle explicite |
| Sandbox | run(ExecutionSpec, scope, time/resource limits) -> SandboxResult | isolation filesystem/réseau/processus, sortie redacted ; deny non qualifié |
| ArtifactStore | put_immutable(content, scope) -> BlobRef; get(ref, scoped access), verify(ref), collect_orphans(cutoff) | digest exact, pas de overwrite ; GC refs-aware |
| Evaluator | evaluate(AcceptanceSpec, artifacts,evidence) -> Verdict | déterministe critères durs ; modèle optionnel subjectif |
| MemoryIndex | search(query, scope, limits), index(AdmittedRef), revoke(ref) | filtre BEFORE search, dérivés révocables |
| EventRelay | claim_outbox(), publish(event, key), acknowledge() | at-least-once, dedup id, no authority |
| IntegrationAdapter | translate_in(ExternalEnvelope) -> ClientCommand; translate_out(ResultRefs) -> ExternalReceipt | profil verrouillé, mapping et provenance, aucune autorisation créée |

## Contrat d'activation

StepInput contient run_id, task_id, step_id, attempt_id, expected_sequence, checkpoint_ref, manifest_ref, fence, deadline, remaining budget, approved context refs. AttemptResult contient les mêmes identités, status, output_refs, state_writes, proposals, evidence_refs, usage/unknown, failure. Résultats non commis sont pending ; résultat tardif = observation, non commit. La décision kernel revalide schema, identité du worker, fence, mandat, état et scope. Les champs d'autorité ne viennent pas d'un LLM.

## Règles sémantiques hors schema

- transitions autorisées selon [TRANSITIONS](contracts/TRANSITIONS.json) + guards spécifiques. CLOSED/terminal ne reprend pas. Guard absent => refus. Un event de ledger post-terminal n'est pas une mutation du state historique.
- Unicité (tenant, principal, command_id) et digest non ambigu. Journal sequence strictement croissante par run ; causal_ref d'un événement racine peut être absent, sinon source valide.
- Task references appartiennent au run/plan accessibles ; DAG sans cycles ; transitions workflow sont bornées.
- Budget conserve limite, réservé, consommé et non résolu. Réservation parent et enfant atomique ; pas de double facturation de settlement.
- Approval/digest vérifie principal, intent complet, cible, version, policy actuelle et expiry ; aucune décision générique. Revalider juste avant dispatch.
- Un modèle ne peut pas construire CommandEnvelope ni choisir scope/principal/runtime reserved fields.
- Le contenu de blob, les sorties LLM, documents et metadata de discovery sont non fiables. Les payloads non conformes sont refusés, aucune écriture/mutation privilégiée.

## Forme d'erreur commune

ErrorEnvelope : code, message_key localisable, correlation_id, retryability (NEVER, SAFE_RETRY, RECONCILE_FIRST), details_ref? accessible. HTTP mapping figure dans architecture/07. Ne jamais utiliser la prose modèle pour choisir retry. La taxonomie doit couvrir UNKNOWN, NOT_FOUND/DENIED, STALE_FENCE, CONTRACT, POLICY_UNAVAILABLE, INTEGRITY et BUDGET, sans révéler l'existence d'une ressource hors tenant.

## Canonicalisation

Utiliser projection sémantique versionnée + JCS, et non un simple tri de JSON sur tous les types. Les vecteurs livrés sous fixtures utilisent volontairement des entrées simples y compris UTF-8, enveloppes clés différentes, integer, true/false et null ; compléter avec golden vectors RFC de nombres et ordre UTF-16 en K003. L'implémentation ne doit pas être déclarée conforme RFC 8785 uniquement à partir de ces exemples.

## Digest d'effet et commandes discriminées

Le type `EffectBinding` est la projection sémantique canonique exacte du mandat d'effet : schema_version, operation_id, run_id, step_id, principal_ref, scope, tool_ref, target_ref, args_hash, risk_class, policy_ref, deadline. Le scope est dérivé/normalisé par le kernel (ensembles triés et dédupliqués), non par le modèle. La version et digest des références sont épinglés au besoin par contrat. JCS + SHA-256 donne approval digest. `args_hash` est le SHA256 canonique du payload validé selon ToolSpec ; les secrets injectés ne font pas partie des args du modèle, leur scope/destination sont liés à la policy. Une modification matérielle impose nouveau binding et approbation. Le registre associe operation_id à clé stable du connecteur et scope d'unicité documenté, pas à attempt_id. Les deux vecteurs EffectBinding de fixtures prouvent localement la différence de digest, pas une décision autoritative.

Toutes les commandes publiques mutatrices ont un payload discriminé (pas d'objet arbitraire), cible et expected_sequence sauf SubmitMission. RESOLVE_APPROVAL authentifie approver côté serveur ; RECONCILE_EFFECT observation facultative est une donnée à vérifier, jamais preuve par déclaration du client. La validation schema ne remplace pas les gardes.

Le mode REPLAY n'est pas un mode de mutation de RunManifest ; il est une requête de reconstruction en contexte no-effect. Resume reprend un run existant, et ne réécrit pas son mode. Les labels NORMAL/FORK_SIMULATION/FORK_LIVE/RERUN sont les modes de création.
