# 03 — Sémantique du runtime durable

**Référence normative — système cible v2.0.** L’agent est non déterministe ; le commit et le rejeu de résultats enregistrés doivent être déterministes à versions et données identiques. Une décision d’autorisation historique est rejouée comme fait enregistré ; une action future exige une autorité fraîche. Ne pas promettre que deux appels LLM reproduisent la même réponse.

## Identités et états

- Un thread regroupe des runs reliés, pas une transaction éternelle. Run = mission admise + workflow/version + manifeste d'exécution. Step = activation logique dans un run ; attempt = tentative de cette activation. Tool operation = intention externe identifiée indépendamment des tentatives.
- Versions figées de workflow, schema, reducers, agent config, prompt, catalogue d'outils et modèles demandés ; résultats, modèle réellement servi, décisions et version policy enregistrés. Les droits effectifs et révocations sont revérifiés avant action ; pinner un workflow ne fige pas les permissions.
- Run transitions :

| De | Vers | Condition |
|---|---|---|
| ADMITTED | READY | mandat, plan initial et ressources valides |
| READY | RUNNING | scheduler obtient lease et budget |
| RUNNING | READY | frontière commise, suite prête |
| RUNNING / READY | WAITING | interruption durable (approval, clarification, retry, dependency, reconciliation, pause) |
| WAITING | READY | événement admissible résout condition ; timeout/expiration peut conduire à arrêt |
| RUNNING | SUCCEEDED | tous critères obligatoires satisfaits et effets obligatoires confirmés ; aucun blocage obligatoire ou effet ambigu concerné |
| RUNNING / WAITING | PARTIAL | contrat autorise subset explicite, preuves disponibles, travaux restants et incertitudes déclarés ; aucune présentation comme succès complet |
| non terminal | CANCEL_REQUESTED | demande autorisée et durable |
| CANCEL_REQUESTED | CANCELLED | tous leases fermés / expirés, effets résolus ou incertitudes explicitement transférées à réconciliation supervisée |
| ADMITTED / READY / RUNNING / WAITING | FAILED | erreur fatale documentée selon policy ; effets non conclus restent visibles et à réconcilier |

Les états terminaux ne reprennent pas en place. SUCCEEDED exige ACCEPT et satisfaction des critères durs ; une incertitude d’effet empêchant la réussite ne peut être masquée par PARTIAL. En cas d’échec, le système réattribue les tâches et effets restant à résoudre au ledger/à la supervision, sans les relancer comme continuation de la branche terminale. Un résultat tardif est journalisé comme observation, pas appliqué à la branche ; un reçu externe tardif ne doit jamais être ignoré s'il concerne un effet réellement parti. Le ledger de réconciliation peut survivre au run terminal. Les commandes doublées dédupliquent ; version d'état attendue vérifiée. Une pause ne tue pas magiquement un effet déjà parti.

## Vérité et atomicité

1. Journal autoritatif des transitions commises, avec séquence monotone par run, identifiants uniques, liens de causalité, version de schéma et digests. Distinct des logs de diagnostics et des traces exportées. Une observation externe non commise comme état s'inscrit au ledger, pas dans Matrix comme réussite.
2. Un checkpoint immuable est la matérialisation d'un préfixe du journal (séquence, hash de contenu, versions, parent). Il accélère l'hydratation et ne constitue pas une seconde vérité concurrente. Le checkpoint et la position du journal, les transitions, les tâches, les écritures acceptées, les écritures de ledger concernées et l'outbox sont commis ensemble dans une transaction locale. Données volumineuses stockées d'abord de façon immuable par hash, références validées avant commit ; orphelins nettoyables selon rétention.
3. Pending writes = résultats d'étapes persistés mais non encore commis dans le state. Ils ne sont visibles ni comme vérité canonique ni comme livrable accepté. En reprise, réutiliser les résultats validés d'activations identiques, en revérifiant version, fence, droits et plan. Les reducers purs bénéficient d'un ordre canonique (node ID, activation ID, index) ; conflit single-writer => échec contrôlé. Reducers commutatifs/associatifs sont utiles mais pas présumés. Les channels éphémères ne participent pas à la reconstruction ; s'ils influencent une décision, enregistrer l'entrée effective.
4. Matrix = projection à watermark du journal, reconstructible, étiquetée par lag. Une projection périmée ne peut autoriser une action. Journal, checkpoint et ledger non exportés sans filtrage.
5. Relay outbox au moins une fois, déduplication consumer via event_id. Échec de publication n'annule pas une transition déjà commise ; retenter borné puis alerter/quarantaine.

## Cycle d'une activation

- Scheduler lit une révision commise. Réserve travail et budgets (tokens/coût/temps/appels/nœuds/stockage/fanout) atomiquement, assigne lease limité et fencing token monotone.
- Worker reçoit état immutable et contexte admissible. Il émet résultat structuré, écritures et commandes proposées. Durée et ressource imputées par consommation réelle/estimation conservatrice, pas par déclaration du modèle.
- Le kernel contrôle l'identité, la version, le fence, le budget, le type, les transitions et la capacité avant d'accepter l'écriture. Une tentative obsolète ne peut plus commettre.
- Barrière d'étape : toutes les tâches obligatoires terminées ou résolution explicite du timeout/échec. Fan-in all-required, quorum explicitement défini, ou best-effort nommé dans WorkflowSpec. Aucun quorum ne cache une contrainte obligatoire.
- Écritures appliquées selon ordre reproductible ; journal+checkpoint+outbox commis ; réservation ajustée. En cas de crash avant commit, reprendre au même point ; après commit, reprendre au suivant. Le résultat enregistré d'un appel LLM peut être réutilisé mais un appel interrompu sans receipt peut être facturé à nouveau : enregistrer coût incertain et ne pas dépasser la réserve.
- Le budget d’un sous-run est prélevé du parent avant lancement ; aucune réservation n’est admise si la somme réservée + consommée excède le plafond. Réconciliation restitue le non utilisé ; coût inconnu garde réserve ou escalade. Backoff avec jitter borné, deadline héritée à partir de l'horloge enregistrée aux points de décision, circuit breaker et nombre maximal d'essais. Ne pas réessayer les refus de politique, les contrats invalides permanents ni les effets ambigus non réconciliés.


## StateSchema et channels

Chaque channel porte channel_id stable, value_schema_ref, version, writer_mode, reducer_ref si applicable, visibility (MODEL_ALLOWED, RUNTIME_ONLY, AUDIT_ONLY, SECRET_REF), durability (CHECKPOINTED, EXTERNAL_REF, EPHEMERAL), read/write scopes et politique de rétention. Le kernel refuse le channel inconnu, la mutation directe et le type incompatible.

| Type | Sémantique |
|---|---|
| LastValue | Un writer logique par frontière ; plusieurs writes contradictoires produisent CONFLICT |
| ReducerChannel | Merge par fonction pure déclarée, ordre canonique et validation de sortie |
| AppendChannel | Ajout immutable d'items identifiés, déduplication selon contrat |
| DeltaChannel | Deltas déterministes et snapshots périodiques ; séquence et checksum vérifiés |
| TopicChannel | Distribution de messages typés par scope, aucune permission impliquée |
| BarrierChannel | Ensemble des tâches attendues et reçues, fermeture selon fan-in défini |
| EphemeralChannel | Scratch non autoritatif ; enregistrer toute entrée influençant un commit |
| SecretRefChannel | Référence opaque, runtime-only ; jamais valeur de credential |

Overwrite est une opération distincte, déclarée et autorisée, ciblant version attendue. Un reducer ne réalise ni I/O ni appel modèle. S'il échoue, ne pas commiter le résultat partiel de la frontière ; enregistrer cause et route de résolution.

## Tâche, tentative, dispatch

TaskState : PLANNED → READY → RUNNING → COMPLETED ou RETRY_WAIT / WAITING / FAILED / CANCELLED / SUPERSEDED. RETRY_WAIT retourne READY à l'échéance admissible ; WAITING revient READY après résolution ; seule une tâche non démarrée peut être SUPERSEDED directement par une nouvelle révision. COMPLETED signifie résultat validé et commité, pas nécessairement mission réussie. FAILED optionnelle reste visible au fan-in. Les dépendances sont sur identités et versions acceptées, jamais sur un nom d'agent.

AttemptState : CLAIMED → STARTED → RESULT_RECORDED → COMMITTED ; erreurs FAILED, EXPIRED, CANCELLED ou STALE. Un résultat durable précommit est réadmissible seulement pour activation identique, à travers nouvelle tentative autorisée si le fence précédent n'est plus valide. Aucune tentative expirée ne s'auto-réactive.

Dispatch d'effet : RECORDED → AUTHORIZED → DISPATCHED → CONFIRMED / FAILED_NO_EFFECT / UNKNOWN ; refus DENIED, expiration/annulation avant dispatch sans effet. Reprise depuis UNKNOWN exige réconciliation vérifiable et décision d'admissibilité. Autorisation et préparation du dispatch sont atomiques localement ; un appel distant déjà parti peut rester in-flight après révocation. L'activation ne commit pas d'effet prétendument réussi sans receipt admissible.

Les quotas sont des plafonds des opérations admises : réserve avant exécution du coût maximal bornable, puis settlement de l'usage. Si un provider ne peut borner le coût, le profil doit refuser ou prévoir une borne conservatrice et politique de risque explicitement autorisée. Tout dépassement facturé malgré la borne est déclaré incident et bloque les nouveaux dispatch ; ne jamais falsifier les compteurs.

## Effets externes et fenêtres de panne

```mermaid
flowchart TD
  I[Intent validé et persisté] --> G{Autorisation fraîche et gate}
  G -->|refus| X[Denied]
  G -->|oui| Q[Dispatch journalisé]
  Q --> E[Appel adaptateur]
  E -->|reçu confirmé| R[Receipt durable]
  E -->|résultat ambigu| U[UNKNOWN]
  U --> C{Réconciliation autorisée}
  C -->|confirmé| R
  C -->|prouvé absent + retry sûr| G
  C -->|indéterminé| H[Blocage et intervention]
  R --> K[Commit état]
```

Un effet peut réussir à distance avant qu'un worker crash ou que l'accusé de réception arrive. Checkpoint, outbox et lease seuls ne règlent pas cette fenêtre. EffectIntent détient une clé stable par opération logique et un digest canonique des paramètres, principal, cible, version outil et périmètre. La clé ne change pas au retry ; mismatch => conflit. Dispatch sous lease et policy fraîche ; fence au service externe si disponible. Chaque modèle/outillage a une classification d'observabilité et d'idempotence (read, idempotent, queryable, non-idempotent). Remote receipt = résultat constaté et référence, pas promesse de succès. Si le service supporte idempotence, utiliser sa clé selon contrat ; sinon vérifier l'existence ou demander une réconciliation, ne jamais retenter aveuglément. Une compensation est un nouvel effet autorisé, jamais un rollback garanti. L'approbation ne garantit ni la réussite ni l'absence d'effet tardif. Si le connecteur ne peut pas borner les risques, l'effet est interdit en mode automatique.

| Panne | Comportement |
|---|---|
| Avant dispatch | Autoriser à nouveau sous même intent si encore recevable |
| Après dispatch, avant receipt | UNKNOWN ; interroger par ref/clé, ou bloquer |
| Après receipt, avant commit | Réutiliser le receipt ; pas de nouvel appel |
| Après commit, avant notification | Relay outbox et déduplication |
| Lease expirée, worker ancien répond | Refuser commit, enregistrer receipt utile et réconcilier |

## Modes d'exécution distincts

| Mode | Entrées | Modèles et outils | Effets |
|---|---|---|---|
| Replay historique | journal, versions et résultats enregistrés | jamais rappelés | aucun, projection/reconstruction seulement ; preuve de divergence si données indisponibles |
| Resume | dernier commit + pending writes admissibles + ledger | ne rappeler que travail incomplet et autorisé | jamais répéter un effet déjà confirmé ou ambigu sans protocole |
| Fork simulation (défaut) | checkpoint historique + delta versionné | appels simulés ou modèles autorisés selon budget et export | sandbox fictif / lecture autorisée ; aucune réutilisation d'approvals du parent |
| Fork live | mandat et branche nouveaux, lineage parent | nouvelle execution des étapes prévues | nouveaux effets distincts uniquement sur nouvelle autorisation ; bloquer répétition accidentelle en vérifiant ledger/intent métier |
| Rerun | nouvelle mission apparentée | nouvelle exécution | nouvelles autorisations et identités |

Le replay n'est vérifiable que si données nécessaires sont retenues et versions disponibles. La suppression légitime de données impose un état replay PARTIAL/UNAVAILABLE plutôt qu'une reconstitution inventée.
