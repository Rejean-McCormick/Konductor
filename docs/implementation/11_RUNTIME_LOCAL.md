# Lancer la première implémentation Konductor

Version 0.4.0.dev0 (non qualifiée). Python 3.12. Profil local-sim seulement. Ouvrir un terminal à la racine du dépôt.

## Installation et exécution

```sh
python -m venv .venv
# Linux/macOS
. .venv/bin/activate
# Windows PowerShell : .venv\Scripts\Activate.ps1
python -m pip install -e ".[http,dev]"
konductor doctor
konductor --home .konductor demo
konductor --home .konductor demo --export
# Approbation explicite uniquement pour l'effet fictif
konductor --home .konductor demo --export --approve-fake
konductor --home .konductor demo --parallel
konductor --home .konductor run list
konductor --home .konductor serve
```

Ouvrir http://127.0.0.1:8765 et saisir le jeton affiché par le terminal. Le serveur est local ; ne pas publier sur Internet. Les sorties de démonstration reposent sur des documents fictifs, un faux fournisseur et un faux outil idempotent.

Pour des documents locaux :

```sh
konductor --home .konductor run submit mon_document.md --goal "Auditer le document"
konductor --home .konductor run execute RUN_ID
konductor --home .konductor run inspect RUN_ID
konductor --home .konductor run events RUN_ID
konductor --home .konductor run checkpoints RUN_ID
konductor --home .konductor run replay RUN_ID
```

## Organisation du code

- `contracts/` et `domain/` : identités, ABI, états, budgets et modèles.
- `kernel/` : propriétaire logique de l'état, admission, journal, commits, planification, reprise.
- `workflow/` et `agent/` : workflows, exécution de nœud, orchestration, contexte, évaluation, réparation.
- `hands/` : contrôle des opérations et des approbations.
- `memory/` : provenance, preuves, artefacts, projection, connaissances et rétention.
- `adapters/` et `ports/` : implémentations et interfaces, fournisseurs simulés par défaut.
- `protocol/`, `web/` : CLI, client, serveur HTTP, console.
- `ops/` : configuration, backup, maintenance, santé.
- `migrations/`, `configs/`, `workflows/` : ressources et exemples de versionnement.

## Phase suivante : qualification massive

**Ne pas interpréter le code présent comme une conformité acquise.** Le lot de construction a volontairement différé les tests. Procéder par couches en lisant la matrice de qualification et le backlog :

1. Installation propre, compilation, static analysis, unit tests, cas ABI.
2. Suites SQLite : idempotence, budget, concurrence, fencing, crash entre chaque transaction, replay/mutation journal.
3. Effets fictifs : approbation périmée, rejet, timeout, réconciliation, aucun effet répété par défaut.
4. Orchestration : branches, DAG, fanout, merge, échec/repair, finalisation et preuve, mémoire, locales. Étendre les capacités non encore câblées.
5. API, SDK et parcours console, validation des entrées, isolation et contrôles d'accès.
6. PostgreSQL, sandbox, OIDC, backup/restauration et exploitation sur banc explicitement autorisé.
7. Intégrations owner après adoption de vrais contrats ; charge, endurance, Q01–Q40 et critères de sortie.

```sh
python -m pytest -q -m "not live and not postgres and not load and not sandbox_real"
```

Les cas inclus sont des points de départ, pas la couverture Q complète. Maintenir le suivi STATE.json avec résultat réel, révision, environnement et preuve. Ne pas lancer les profils partagés, appels réseau, conteneurs ou intégrations live par défaut. Ne pas cocher DONE avant acceptation selon le backlog.

## Compléments V0.2

Les workflows `audit-agent`, `audit-conditional`, `audit-map-reduce`, `audit-human-review`, `audit-delegated` sont disponibles en plus des trois workflows originaux. Les lancer via `run submit --workflow ID` ; les exécutions de revue peuvent être reprises dans la console (Interruptions) ou via `run resume RUN_ID --interrupt ID --response-file decision.json`. Le fichier JSON contient exactement decision (APPROVE/REJECT) et interrupt_id ; la décision ne confère aucun droit sur un outil.

L'API expose aussi /v2/runs/{id}/children, /interrupts, /plan, le chargement de bundles /v2/workflows, les candidats de mémoire et les schémas /v2/schemas/{name}. Les extensions de plan sont owner-controlled à une frontière READY antérieure à l'évaluation.

```sh
konductor workflow list
konductor workflow load path/to/bundle.json
konductor ops worker --max-ticks 10
konductor ops backup backup-directory
konductor ops verify-backup backup-directory
konductor ops restore-quarantined backup-directory restored-directory
```

Les backups exigent un arrêt préalable des writers. La restauration ne peut pas être démarrée tant que le marqueur RESTORE_QUARANTINE est présent ; aucune activation automatique. Les runs actifs d'une révision de runtime antérieure nécessitent une migration explicite et ne sont pas repris silencieusement. Ne pas utiliser le code partagé ou externe en production sans qualification. Voir [audit de couverture](AUDIT_COUVERTURE_CODE_V0.2.md).

## Compléments V0.3

Voir [matrice des 27 tickets et nouvelles routes](COMPLEMENTS_V0.3.md). Les profils preview sont décrits dans [le guide de déploiement](../../deployment/README.md). La phase de tests ne commence que sur instruction de l'opérateur.

## Deferred qualification campaign

`konductor qualify --repo .` lists candidate checks without executing them. Use `konductor qualify --repo . --output qualification-v04` only when ready to execute the local campaign. Backups through the CLI now require `--writers-stopped`.
