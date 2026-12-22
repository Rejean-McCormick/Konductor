# 09 — Qualification et preuves

## Stratégie de test

Niveau 1 unit: pure functions, enums, invariants, canonical form, reducers, DAG, guards, budget. Niveau 2 contract: schema rules, golden vectors, client auth reserved fields, error semantics et exemple de transition. Niveau 3 intégration: store durable, migrations, worker, fake provider et fake effects, artifact store, command dedup, external ledger, projection. Niveau 4 faults: tuer/reprendre, duplications, horloge, lease, lost receipt, relay; environnement éphémère. Niveau 5 security/qual: ACL, injection, sandbox, provider export, retention, cross tenant, versioning, profile integration. Niveau 6 load/chaos/DR: seulement profil qualifié et mandat.

**Règle:** ne jamais implémenter un test qui asserte juste qu'un mock a été appelé lorsque l'exigence porte sur une mutation ou absence d'effet ; vérifier l'état durable, compteur externe fake, hash, event sequence, receipt, scope et budget. Rejouer les mêmes cas sur SQLite puis PostgreSQL pour invariants de port.

Les scénarios Q01–Q40 sont normatifs dans architecture/06 ; [QUALIFICATION_MAP](tracking/QUALIFICATION_MAP.json) associe tâches et tests cibles. Les noms de fichiers cibles suivent `tests/qualification/test_qXX_<slug>.py`. Marquer `live`, `postgres`, `load` et `sandbox_real` séparément. Les tests fake ne passent jamais pour des preuves de production.

## Exemples de tests impératifs

| Test | Assertions principales |
|---|---|
| Q05 | Panne après pending avant commit : dernière séquence/st_hash inchangés ; reprise commit une seule fois ; aucun nouveau coût connu déjà matérialisé |
| Q06 | Rejouer journal enregistré avec ports réseau interdits ; compte model/tools=0 ; hash final attendu identique |
| Q08 | Fake tool incrémente compteur durable puis timeout : ledger UNKNOWN ; appel direct retry refusé ; reconcile returns receipt ; compteur=1 ; reprends suite |
| Q10 | T1 claim/fence1 puis expiry, T2 fence2 : résultat T1 ne commit pas ; receipt externe tardif enregistré séparément |
| Q11 | Deux threads synchronisés réclament même budget : une réservation au plus si insuffisant ; pas de soldes négatifs ; usage inconnu reste reserve |
| Q13 | Approval sur amount/target A, tentative de modifier vers B : digest mismatch, zero tool effect |
| Q14 | PolicyAllow à admission, Deny juste avant dispatch : no call, trace code stable |
| Q15/Q22 | Texte d'un fichier ou réponse d'outil propose nouvel admin/secret/tenant : refus reserved fields et target hors scope |
| Q16 | Chaque accès (API, DB port, artefact, cache, index, stream) depuis tenant B sur A : refus sans existence révélée |
| Q18 | Critic émet ACCEPT mais EvidenceRef manquante : aucun SUCCEEDED, repair/partial/failure conforme |
| Q19/Q40 | Annuler après dispatch, receipt arrive tard : terminal ne mute pas ; ledger trace observation ; compensation gated |
| Q21 | Fixture fr-CA/en/locale hors profil : même décision/code/ID, hash machine égal hors rendu |
| Q29 | Restaurer DB et blobs sur temp isolé, inspecter intents orphelins, no dispatch jusqu'à réconciliation |
| Q32 | vrai sandbox : denied réseau et filesystem hors scope, quotas enforced, secret non accessible ; faute si mécanisme absent |

## Golden vectors

Les [fixtures](fixtures/README.md) sont synthétiques et non sensibles. Les vecteurs JCS simples testent canonical bytes et digest, compléter RFC 8785 avec cas de unicode UTF-16, nombres, négatifs et grandes valeurs. Le code de validation doit rejeter NaN/Inf et nombres hors plage approuvée. Les fixtures d'invalidité testent rejection structured schema ; les invariants d'auth et transactions nécessitent exécution future.

## CI et preuve

Ordre : lock/env → lint/format → type check → schema+golden → unit → integrations SQLite → fault/security → qualification locale → build, puis conditionnels PostgreSQL, sandbox réel, adapter contract tests, UI, load/DR. Conserver rapport JSON/JUnit avec révision commit et environnement, artefacts safe, hash. Échec d'une gate bloque la promotion, pas forcément les tâches indépendantes d'un autre lot. Avoid flaky retries cachés : enregistrer incident et test reproduit.

Exemple de record de preuve : `proof_id`, task_id, qualification_ids, checkout revision/digest, tool version, environment profile, command, time UTC, exit code, counts pass/fail/skip, artifact_ref/hash, limits, outcome PASS/FAIL/NOT_RUN/SKIPPED. Un exécutable ou test déclaré mais non lancé ne reçoit pas PASS. Ne pas stocker tokens ou données privées dans proof ; redaction avant sortie.

## Definition of Done d'un lot

Tous critères du ticket satisfaits, tests positifs et négatifs ajoutés et réellement lancés, régressions du scope passées, sources de preuves, schémas/versions compatibles, modifications documentées, aucune API/stub trompeuse, état et next action clairs. Réserves (dépendance live, non applicable par profil) explicites. Dans les tickets de qualification sécurité, un seul effet interdit ou fuite avérée = FAIL. Aucun score synthétique de maturité.
