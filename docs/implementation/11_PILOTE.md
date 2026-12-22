# 11 — Pilote end-to-end de référence (LOCAL_SIM)

Objectif : démontrer une mission complète reproductible sans réseau, permission externe ni coût modèle réel. Utiliser fixtures synthétiques du dossier, importées dans temp path isolé avec ACL local-sim. Le système cible doit pouvoir évoluer vers données utilisateur autorisées, mais ce pilote reste reproductible.

## Cas

Un dépôt de démonstration contient trois documents (voir fixtures/pilot/). Mission : inventorier nombres et hashes, lire les deux notes de conception, signaler incohérences et livrer rapport structuré de constat et preuve. Une opération fictive d'export de rapport est proposée, mais un fake tool demande approval. Le rapport final n'est accepté que si critères obligatoires sont satisfaits.

Workflow : Intake(D0) → Inventory(D0) → Analyze(D1 fake ou D2) → ValidateEvidence(D0) → ConditionalRepair → ApprovalInterrupt(fake) → FakeExport → Finalize. Variante D4 distribue lecture deux documents puis fait fan-in all_required. Cas d'approbation refusée conduit à PARTIAL si rapport local accepté et fake export explicitement optionnel, sinon FAILED. Le code doit être testable avec fake provider qui ne dépend ni d'un secret ni du réseau.

## Séquence de recette

1. Initialiser store temp et fake profile ; enregistrer catalogue/version, fake providers, tool/capability et WorkflowSpec.
2. Soumettre ClientCommand unique avec principal local-sim et acceptance, budget fini. Verify ack, Run IDs.
3. Tick scheduler, enregistrer checkpoint/ref. Crash volontaire après pending; rouvrir DB et vérifier reprise.
4. L'agent retourne une lacune valide référencée et une lacune sans source (cas négatif) ; evaluator exige réparation. Si non réparable, pas de SUCCEEDED.
5. Proposer export fictif; vérifier WAITING + ApprovalRequest digest. Rejeter une décision différente, puis approuver exact selon scénario.
6. Déclencher fake effect compteur durable, simuler timeout avant receipt. Assert UNKNOWN sans retry aveugle. Reconcile par key, receipt et event, compteur final 1.
7. Finalizer assemble report + EvidenceRef + manifest d'artefact avec hash. Verify SUCCEEDED seulement si toutes exigences obligatoires satisfaites.
8. Replay complet: aucun appel modèle/tool, mêmes hashes; fork simulation depuis checkpoint: branche nouvelle, aucun effet live ni permission héritée.
9. Restore backup isolé et vérifier intégrité/reconciliation; contrôler les états UI/CLI/API.
10. Rejouer variantes refus/expiry, budget épuisé, conflict, tenant B, stale lease, locale différente; vérifier erreurs et traces.

## Assertions

Sources byte-exact hashes, preuves de référence path/version, contraintes, résultat lisible et machine, coût known/estimated/unknown distinct, event sequence strict, checkpoint hashes stables, effect fake compté une seule fois, aucune mutation du dossier source, aucun accès réseau. Trace des attentes et des fixtures, exit code et résultat des tests. Un pilote local réussi ne qualifie ni effet réel ni déploiement partagé.

## Livrables

Workflow bundle versionné, fake fixtures et tests Q01–Q25 applicables, commande CLI/pilote reproductible, rapport de preuves et statut. Les fixtures dans ce kit illustrent inputs/contracts ; les tests et exécutables sont à construire dans K038.
