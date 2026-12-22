# 01 — Profil technique de réalisation de référence

## Stack et discipline

Le profil de réalisation LOCAL de référence utilise Python 3.12 (minimum de départ), librairie standard pour primitives, dataclasses ou Pydantic pour frontière validation (Pydantic v2 recommandé), JSON Schema Draft 2020-12 pour ABI, RFC 8785 JCS via bibliothèque qualifiée, SQLite local avec transactions durables et migrations. PostgreSQL devient l'implémentation TEAM/ENTERPRISE. Utiliser SQLAlchemy Core et Alembic si cela réduit les écarts dialectaux ; les transactions d'autorité doivent rester explicites et testées sur chaque moteur. FastAPI + ASGI pour façade HTTP, Typer ou argparse pour CLI, pytest et Hypothesis pour tests, OpenTelemetry pour instrumentation. Console React/TypeScript côté opérateur à partir d'OpenAPI et client généré ou typé. Aucun service tiers, LLM, vector DB, bus ou framework agentique obligatoire pour développer le noyau.

Ce profil est une décision de réalisation documentaire. Les versions de dépendance concrètes sont résolues et lockées lors de K001 ; vérifier disponibilité, licences et intégrité, ne pas inventer des versions. Les commandes ci-dessous sont cibles à créer puis vérifier. Windows PowerShell et Linux/macOS shell sont pris en charge ; pas de chemin absolu codé ni de secret commité.

## Principes de modules

- Package `konductor` sous `src/`; types et contrats dans package transversal pur, domain code sans FastAPI/SQL ORM/provider.
- Types stricts, validation externe en frontière, IDs et enums machine stables, erreurs typées. Éviter dict non typé pour contrôle, ACL ou décisions. Les payloads de domaine restent validés par schema Ref.
- API synchrone du kernel pour transaction ; tâches longues hors transaction en worker. Concurrence réelle par leases et fencing, pas exclusivement via verrous en mémoire ou asyncio.
- Horloge injectée, ID factory injectable, random/jitter injectable ; fake deterministe en tests.
- Paths relatifs, UTC, encodage UTF-8, dates localisées au rendu seulement. Coûts atomiques entiers par devise, pas float.
- Aucun accès réseau dans tests par défaut ; fake provider, fake tools, fake clock, fault injector. Side effects réels uniquement dans suites explicites sous mandat.
- Les clés, créneaux de transport et données sensibles dans env/vault, jamais contenu du manifeste ni fichier de fixture.
- Utiliser configurations validées, profil par défaut LOCAL_SIM avec fake providers ; il refuse les effets réels.

## Bootstrap et commandes cibles

| Action | Commande de référence |
|---|---|
| Créer environnement | `python -m venv .venv` |
| Installation dev | `python -m pip install -e ".[dev]"` après bootstrap et dépendances verrouillées |
| Formatter/lint | `python -m ruff format --check .`, `python -m ruff check .` |
| Typage | `python -m mypy src/konductor` |
| Tests unitaires | `python -m pytest tests/unit -q` |
| Contrats et vecteurs | `python -m pytest tests/contracts -q` |
| Intégration locale | `python -m pytest tests/integration -q` |
| Fault injection | `python -m pytest tests/faults -q` |
| Qualification | `python -m pytest tests/qualification -q` |
| Suite locale | `python -m pytest -m "not live and not postgres and not load" -q` |
| Lancer CLI | `python -m konductor --help` |
| Serveur local | `python -m konductor serve --profile local-sim` (loopback) |
| Console | commandes `npm ci`, `npm run lint`, `npm test`, `npm run build` sous `frontend/` une fois K037 réalisé |

L'interpréteur doit être celui de l'environnement activé. Les scripts de CI vérifient le lock sans le régénérer automatiquement. `pytest` markers live/postgres/load exclus par défaut ; si non disponibles écrire NOT_RUN avec raison. Aucun test fake ne qualifie un effet externe réel, une sandbox réelle ni une base PostgreSQL.

## Critères de qualité de code

Tout PR/lot comporte contrat clair, Type hints, tests positifs et négatifs, erreurs explicites, fichiers limités au scope, absence de secret, pas de TODO bloquante déguisée, doc/version si comportement change. Tout accès DB passe par adapter ; une transaction ne contient ni appel réseau ni modèle. La qualité métier se prouve par contrat, pas par couverture seule ; un test skipped ne passe pas. La performance est mesurée sur profils, jamais supposée.

## ADR de réalisation

Les décisions effectives de langage/version lock, store, dépendances, transport, sandbox et profil d'exploitation sont consignées sous `docs/adr/` avec circonstances, choix, alternative, impact, vérifications et statut. Ce document fournit des défauts pour avancer sans bloquer sur des détails réversibles. Ne pas modifier les décisions de système A01–A18 sans autorité explicite.
