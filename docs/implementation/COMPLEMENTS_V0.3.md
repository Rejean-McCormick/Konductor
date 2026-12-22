# Konductor 0.3.0.dev0 — Lot de construction étendu

**21 décembre 2026.** Le dépôt reprend les 27 tickets marqués PARTIEL dans l'audit V0.2. La référence normative v2.0 reste inchangée. Le travail de construction source est distinct de la conformité fonctionnelle. Tous les cas Q01–Q40 restent NOT_RUN; aucune promotion ni activation distante effectuée. Les anciens tests de V0.2 ne démontrent pas la validité de cette version.

## Matrice de réalisation des 27 compléments

SOURCE signifie du code substantiel ajouté, non qualifié, et non DONE. Les dernières limites et vérifications restent explicites.

Ticket | Couverture | Points d'entrée | Reste à vérifier / limite
---|---|---|---
K001 | PARTIEL | scripts/lock_dependencies.sh, requirements/*.in, qualification.yml | Générateur de verrou à hashes prêt; aucun lock résolu vérifié, aucun install propre exécuté.
K003 | SOURCE | contracts/canonical.py, tests/unit/test_completion_v03.py | Profil entier strict, doublons, Unicode et limites; vectors étendus à exécuter.
K004 | SOURCE | contracts/records.py, contracts/projections.py, protocol/api.py | Records ABI durables, résolution scoped, projections Run/Plan/Mandate; conformité de tous DTO et limites à vérifier.
K005 | SOURCE | kernel/transitions.py, scheduler.py, recovery.py, commit.py, hands/service.py | CAS/fencing et audit des états cœur; vérifier les gardes métier et les états périphériques.
K010 | SOURCE | workflow/validation.py, domain/channels.py, contracts/projections.py | WorkflowSpec, schémas, règles terminales et validation du graphe; capacités propriétaires non fournies.
K011 | SOURCE | domain/channels.py, kernel/commit.py, migrations/003_completion.sql | Contrat des écritures, type, taille, writers persistants; tester les réducteurs et conflits.
K013 | SOURCE | kernel/reservations.py, scheduler.py, subruns.py, agent/gateway.py | Charges modèles et coûts réservés, incertitude, réservations hiérarchiques; vérifier règlement concurrent.
K017 | SOURCE | kernel/reductions.py, journal.py | Rejeu par deltas versionnés et hash chain indépendant des snapshots; ancien journal signalé legacy.
K018 | SOURCE | kernel/forks.py, service.py | Delta restrictif, réutilisation pure fermée par dépendances, live refusé; ancienne version non reprise automatiquement.
K019 | SOURCE | kernel/cancellation.py, recovery.py, retries.py | Annulation récursive, clôture/fencing, réconciliation et retries bornés; crash multiworker à tester.
K020 | SOURCE | memory/inbox.py, adapters/ops/relay.py, kernel/worker.py | Inbox persistante, relay tenant, watermark et dédoublonnage; tester livraison et reprise.
K021 | SOURCE | hands/registry.py, mediation.py, service.py | Schémas I/O, catalogue immuable, pin, mandat, approbation et profils.
K024 | SOURCE | hands/compensation.py, adapters/fake/tools.py, protocol/api.py | Nouvelle mission de compensation simulée, lien au reçu original et autorisation indépendante; connecteurs réels non fournis.
K026 | SOURCE | agent/remote.py, gateway.py, profiles.py, adapters/models/openai_compatible.py | Profil distant opt-in, egress, prix borné, broker, pin et sélection pré-dispatch; aucun appel réseau ni fallback après incertitude exécuté.
K028 | SOURCE | agent/registry.py, episode.py, proposals.py, kernel/interrupts.py | Registre durable, 6 types de propositions, décisions et clarification. TOOL_INTENT/VERDICT consultatifs: jamais dispatch/verdict autorisé par le modèle.
K029 | SOURCE | workflow/router.py, local_catalog.py, ops/benchmark.py | Routage D0-D4 selon capacité/budget/volume, workflows réels et benchmark comparatif préparé. Pas de qualification comparative ni routage sémantique général.
K030 | SOURCE | kernel/plan_service.py, planner.py, subruns.py, commit.py | Plan DELTA gouverné, agents, sous-runs récursifs read-only; handoffs live volontairement fermés et supersede général restant à étendre.
K032 | SOURCE | kernel/repair_service.py, agent/repair.py | Nouvelle mission sans effet, lien de réparation borné, digest des défauts; pas de succès hérité.
K033 | SOURCE | memory/experience.py, admission.py, protocol/api.py | Recettes versionnées, revue de digest, provenance, TTL, index lexical; embeddings optionnels non intégrés.
K034 | SOURCE | memory/retention.py, contracts/records.py, protocol/cli.py | Révocation transitive, denial de lecture, purge locale offline par digest et références survivantes; journaux retenus et copies externes à traiter par owner.
K038 | SOURCE | ops/benchmark.py, ops/faults.py, tests/*/test_completion_v03.py | Benchmark synthétique et injecteurs de panne, tests écrits; pas exécutés.
K039 | SOURCE | adapters/store/postgres.py, adapters/store/scope.py, deployment/postgres/enable_rls.sql | Composition PG, RLS forcée, verrous par tenant et scope; aucune DB de staging qualifiée.
K040 | SOURCE | adapters/ops/sandbox_tool.py, sandbox.py, adapters/auth/broker.py | Sandbox offline job épinglé et approbation Hands, broker à usage unique pour modèle; runtime conteneur non testé.
K044 | SOURCE | adapters/auth/team.py, protocol/auth.py, api.py, ops/circuit.py | OIDC clé épinglée et scope owner, metrics minimisées et breaker; SLO/dashboards et fédération réelle à qualifier.
K045 | SOURCE | ops/backup.py, protocol/cli.py | Backup local atomique offline, revue/quarantaine/activation de terminaux sans effet ambigu; DR partagé et rapprochement externe à qualifier.
K046 | SOURCE | ops/quotas.py, cells.py, pools.py, deployment/README.md | Quotas et bindings versionnés, workers équitables scopés et cellules épinglées; infra distribuée et capacité globale cellule à qualifier.
K047 | PARTIEL | ops/release.py, scripts/release_manifest.py, qualification.yml | Vérificateur Ed25519, promotion et rollback conditionnels, générateur SBOM/manifeste; clés, locks résolus et vrais rapports de qualification non fournis.

## Contrats non disponibles

K041 (IK, Orgo, Konfid), K042 (diK, Spek), K043 (MCP/A2A) restent BLOQUÉS par les contrats et l'autorité propriétaires. Les adapters restent fermés. K048 est la campagne de qualification: elle n'a pas été lancée. Aucun contrat fictif, secret, preuve ou lock externe inventé.

## Nouveaux parcours
- `GET /v2/records/{kind}/{id}/{version}`, `GET /v2/runs/{run_id}/proposals`.
- `POST /v2/runs/{run_id}/repair`: expected_sequence, reason; nouvelle mission bornée. `POST /v2/runs/{run_id}/compensation`: expected_sequence, operation_id; effet distinct sous approbation.
- `POST /v2/experience`: title, steps, evidence_refs, ttl et previous optionnels; review/revoke et recherche par provenance.
- `POST /v2/artifacts/{id}/{version}/revoke`: révocation logique (pas purge automatique). `konductor ops purge-local JOB DIGEST --writers-stopped` seulement après arrêt et revue.
- `GET /v2/ops/metrics`, `POST /v2/ops/relay`: scopes opérateur; télémétrie sans contenus.
- `konductor ops benchmark --repetitions 5`, `konductor ops review-restore PATH`, `konductor ops activate-restore PATH REVIEW_DIGEST --writers-stopped`.

## Conditions d'exécution et suite

1. Installer Python 3.12 et résoudre/valider les locks réels avec `scripts/lock_dependencies.sh` (réseau et package index autorisés). Ne pas activer de profil preview.
2. Rendre exécutables la campagne locale, les cas de migrations 001–003, les tests de concurrence et d'interruption. Lancer `python -m pytest -q -m "not live and not postgres and not load and not sandbox_real"`. Capturer chaque bug, améliorer le code, répéter.
3. Exécuter benchmark D0–D4/injections, validation ABI et rejeu; confronter les 40 scénarios de qualification. Le fichier `tracking/STATE.json` demeure l'autorité d'état.
4. Obtenir les contrats manquants et configurer les services externes exclusivement en staging autorisé. Les modèles, clés OIDC, base PG, conteneurs, cellule, stockage, réseau et politiques réelles ne sont pas provisionnés par cette archive.
5. Fabriquer le SBOM à partir de l'environnement installé, les attestations réelles, signer et faire vérifier par l'owner. Ne jamais promouvoir d'après la seule présence de sources.

Le code actuel n'est pas certifié production. La nouvelle migration est additive. Les runs actifs antérieurs ne reprennent pas silencieusement; tester restauration et migration, conserver les anciens catalogues pour expertise de reçus, et prévoir une procédure spécifique pour les anciennes versions d'outils. Les modèles externes restent désactivés par défaut. Les scripts de purge et de restauration ne sont pas lancés automatiquement.
