# 08 — API, SDK, console et intégrations

## Façades et séparation

HTTP routes normatives dans [architecture/07](../architecture/07_PROTOCOL_ET_CONTRATS.md). K035–K037 implémentent une seule couche service Kernel derrière les façades. Auth source via credential binding réel ou fake explicitement local-sim. Ne jamais accepter tenant/principal d'un header texte non authentifié. Tests identiques pour CLI/HTTP : même payload métier et principal, mêmes décisions ; seulement transport/présentation diffèrent.

Mapping minimal:
- POST /v2/runs → ClientCommand SubmitMission, auth → PrincipalContext, validation, 202 ack.
- GET /v2/runs/{id} → inspect scoped, status/watermark, 200 ou DENIED/NOT_FOUND uniforme.
- POST /v2/runs/{id}/commands → discriminated command, expected sequence, digest.
- GET /v2/runs/{id}/replay?through=sequence → reconstruction no-effect en lecture autorisée, réponse structurée avec hash et limites ; si coûteux appliquer deadline/budget et retourner diagnostic explicite, jamais fork automatique.
- GET events et SSE → page/stream filtrés par scope, resume after sequence, CURSOR_EXPIRED.
- fork, approval, effects, reconcile, artifacts, catalog → mêmes services dédiés et ACL.
- ErrorEnvelope code/message_key/trace_id/retryability : aucune stack ou secret dans HTTP.

La façade ne commite pas ; elle transmet ClientCommand et contexte authentifié. Les modèles d'entrée HTTP rejettent champs réservés ; l'OpenAPI expose schemas publics seulement. SDK peut retry une commande avec le même command_id et digest ; n'invente pas succès 202. Streams séparés de la preview modèle ; client déduplique event_id, recolle un snapshot sur cursor expired.

### CLI

Construire `konductor workflow validate`, `run submit/inspect/events/pause/resume/cancel/replay/fork`, `approval list/decide`, `effect reconcile`, `artifact get`, `doctor`. Sorties JSON machine par défaut pour automatisation ou flag explicite, affichage localisé distinct. Codes retour non-zéro en erreur; ACK d'admission n'est pas réussite métier. Aucun CLI ne bypass policy même s'il fonctionne localement.

### Console

Créer UI à partir de DTOs, pas des tables SQL. Parcours run + DAG + timeline + approvals + effects + artifacts + budget + replay/fork + operations. Afficher états exacts, PARTIAL, UNKNOWN, lag et expiry ; jamais masquer les inconnues. Les boutons approbation/annulation/fork live sont soumis à auth serveur, confirmation exacte et version attendue. Tester clavier, focus, locales, erreurs, données hors scope, retries. Aucune API de debug exposant état interne ou prompts.

## Contrat d'adaptateur tiers

K041–K043: chaque intégration a manifest comprenant owner, version/pin, schema/version, mapping input/output, authority, principal/workload binding, scope, required data, permission, retries/idempotency, reconciliation, fixture refs. Désactivé par défaut et absent de registry actif jusqu'à qualification. Construire fakes/local fixtures pour mapping et contrôles. Si contrat propriétaire réellement non fourni, tâche de l'adaptateur live BLOCKED, sans inventer champs de JWT ou profil IK. Le port natif et autres tâches continuent.

| Adaptateur | Réaliser côté Konductor | Gate |
|---|---|---|
| IK | mapping d'un profil adopté et refs d'artefacts ; idempotence de demande/receipt | pin source et fixtures compatibles |
| Orgo | request de travail limité, receipt de statut/preuve | aucun changement de Case/Task autonome |
| Konfid | PolicyAuthority/ApprovalAuthority via contrat réel, fraîcheur et scope | refus si indisponible, Q13–Q16, Q26, Q31 |
| diK | lexical ref + revision + locale et provenance/absence explicite | respect ML et pin |
| Spek | mandat recette/read refs, résultat versionné | aucune publication implicite |
| MCP | registre d'outils autorisé, schemas bornés, identité/audience, Hands dispatcher | pas de discovery auto-active ni token passthrough |
| A2A | task remote, refs résultat, status/reconcile | sous-mandat, effet ambigu, budget et scope |

Aucun module d'intégration ne dépend du store SQL. Les credentials vivent dans broker; l'adaptateur ne reçoit que le minimum nécessaire. Les tests live utilisent exclusivement environnements et données explicitement autorisés, jamais le compte réel par défaut.
