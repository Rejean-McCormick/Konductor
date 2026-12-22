# 12 — Réalisation des profils de production

Les tâches K039–K048 vont au-delà de la première preuve locale. L'architecte n'introduit pas des microservices pour cocher une case : même ABI, premiers composants distribués uniquement derrière ports.

## TEAM

- Adapter PostgreSQL avec migrations, FK scope, CAS run/lease/budget et outbox, vraie concurrence. Rejouer tests de stockage et fault injection. Aucun résultat SQLite ne qualifie PostgreSQL.
- Auth OIDC/workload vérifiée selon configuration et policy port ; isolation tenant, cache/index/blob/stream. JWT émis par autorité réelle, validation signature/issuer/audience/expiry et mapping tenant selon contrat ; pas d'auth fictive.
- Worker process séparé, file durable ou table scheduling, quotas per tenant, fair scheduling, TLS, secrets brokerés.
- Artifacts store partagé, URLs non autorisantes, digests et accès. Retention/purge joints avec backup policy.
- Console et BFF, health/readiness, logs redacted tenant-safe ; accès administrateur explicite.

## ENTERPRISE / CELL

- Config immutable signée où requis, région/traitement, identity binding et policy fraîche, pool par classe de risque, isolations réelles sandbox, secrets TTL.
- Pools avec breaker, backpressure, rate limits, dead letters. Observability OpenTelemetry derrière port, export allowlisted et minimisé ; alertes SLO.
- Cell routing tenant→cell, source d'autorité de chaque run unique, pas de DB mutable cross-cell ; migration owner-approved avec arrêt/restore/reconciliation.
- Backup restore cohérent journal/ledger/blobs, vérification; reprise réelle interdite avant réconciliation des intents post-backup. RPO/RTO mesurés.
- Qualification charge/fault/adversarial sur infra isolée; P95 queue, coût/mission acceptée, recovery, lag, UNKNOWN age, quotas. Valeurs SLO décidées par profil et mesurées, jamais promesses chiffrées non prouvées.

## Release

- SBOM, locks, manifests de build, checksums, schema/reducer ABI, compatibilité, changelog, migration tests.
- Signatures selon policy, version immuable, canary du noyau/Hands. Rollback du logiciel n'est pas rollback d'un effet ; drain anciens runs ou adaptation explicite.
- Runbook incident conforme architecture/10 : inconnu → reconciliation, policy down → fail-closed, corruption → isolate/recover, quota → no dispatch, stale fence → no commit.
- Les gates CI et release distinguent référence locale, qualification de composant, environnement staging et autorisation production; aucun déploiement automatique sans mandat.

## Qualification finale

Rassembler Q01–Q40 par profil et capacité, résultats explicites, doc d'installation réellement testée, report d'intégrité, ADRs, licences, sécurité et preuve de reprise. Un adaptateur tiers non disponible est désactivé, marqué NOT_RUN/BLOCKED ; ne jamais prétendre « toutes intégrations opérationnelles ». Le produit complet peut faire l'objet de releases par profil, chacune déclarant ses limites. Aucun ticket DONE ne permet à lui seul de publier.
