# Konductor

**Moteur universel d'intelligence artificielle agentique, durable, adaptatif et gouverné.**

Konductor transforme une mission en travail vérifiable. Il orchestre le raisonnement, les modèles, les agents, les outils, les workflows, les connaissances et les contributions humaines à travers un noyau d'exécution propre, indépendant des fournisseurs et des frameworks. Les agents disposent d'une autonomie bornée : ils proposent, élaborent et agissent sous mandat ; le noyau autorise, ordonne, enregistre, vérifie et reprend.

> **Architecture de référence v2.0 — spécification complète du système cible.** Ce README décrit le fonctionnement normatif du produit achevé, pas son état de livraison. L'état factuel du dépôt et les preuves disponibles sont consignés dans [État de réalisation](docs/statut/ETAT_REALISATION.md).

## Implémentation étendue — 0.3.0.dev0

Le code natif est maintenant présent dans `src/konductor/`. Le profil local-sim est le défaut de construction, à qualifier sur données synthétiques ; V0.3 n'a pas été testé fonctionnellement. [Guide de lancement et phase de qualification](docs/implementation/11_RUNTIME_LOCAL.md).

```sh
python -m pip install -e ".[http,dev]"
konductor demo --export --approve-fake
konductor serve
```

Le [lot V0.3 des 27 compléments](docs/implementation/COMPLEMENTS_V0.3.md) décrit les modules ajoutés, les limites et les commandes de la prochaine phase. L’[audit V0.2](docs/implementation/AUDIT_COUVERTURE_CODE_V0.2.md) reste historique. Les essais ciblés antérieurs ne qualifient pas la V0.3. Les 40 qualifications restent NOT_RUN.

## Capacités du système

- Exécution déterministe, invocation simple, workflow hybride, agent autonome borné ou équipe adaptative.
- Workflows typés, versionnés, composables et extensibles, plans dynamiques et sous-runs isolés.
- Noyau transactionnel : journal des transitions, checkpoints, reprise, rejeu sans effets, branches, annulation et récupération.
- Médiation de tous les appels modèles/outils, approbations liées aux effets, isolation, contrôles d'accès, budgets et traçabilité.
- Gestion du contexte, connaissance et expérience avec provenance, artefacts immuables, validation et apprentissage gouverné.
- Évaluation contractuelle des résultats, réparation bornée et finalisation fondée sur les preuves.
- Interfaces CLI, API, SDK et console opérateur ; intégration via ports indépendants et profils propriétaires.
- Fonctionnement autonome local ou déploiement partagé, évolutif, isolé par tenant et observable.
- Langues indépendantes de l'identité, des décisions et des contrats.

## Architecture

```mermaid
flowchart TB
  Client[Utilisateur ou système] --> P[Protocol]
  P --> K[Kernel Konductor]
  K --> W[Workflow]
  W --> A[Agent et model gateway]
  A --> W
  W --> K
  K --> H[Hands / effets]
  H --> K
  K <--> M[Mémoire et artefacts]
  K --> O[Observabilité / opérateur]
  P --> G[Autorité et politique]
  K --> G
  A --> G
  H --> G
  M --> G
```

Les six plans fonctionnels restent séparés. La sécurité, la politique, l'évaluation, la traçabilité et l'observabilité traversent les six plans. Un seul propriétaire logique commet les transitions : **le Kernel Konductor**. Les composants sous-jacents peuvent être remplacés sans déplacer l'autorité ni modifier les contrats publics.

### Niveau d'agentivité

| Mode | Mécanisme |
|---|---|
| D0 | Fonction déterministe |
| D1 | Modèle spécialisé |
| D2 | Workflow hybride |
| D3 | Agent autonome borné |
| D4 | Équipe d'agents ou sous-workflows |

Le moteur choisit le mode minimal admissible suffisant pour la mission ; l'agentivité n'est pas synonyme de risque ni d'autorisation.

## Documentation officielle

Le [point d'entrée de la référence d'architecture](docs/architecture/00_REFERENCE.md) est le document principal. Il donne accès à tous les contrats normatifs. Le [glossaire](docs/architecture/15_GLOSSAIRE.md) établit le vocabulaire commun.

- [Architecture et décisions](docs/architecture/02_ARCHITECTURE.md)
- [Runtime durable](docs/architecture/03_RUNTIME_DURABLE.md)
- [Agentivité, contexte et évaluation](docs/architecture/04_AGENTIVITE_ET_QUALITE.md)
- [Sécurité et intégration kOA](docs/architecture/05_SECURITE_ET_ECOSYSTEME.md)
- [Contrats et qualification](docs/architecture/06_CONTRATS_ET_QUALIFICATION.md)
- [Protocoles et interfaces](docs/architecture/07_PROTOCOL_ET_CONTRATS.md)
- [Workflows et SDK](docs/architecture/08_WORKFLOWS_ET_EXTENSION.md)
- [Modèles, mémoire et données](docs/architecture/09_DONNEES_ET_MODELES.md)
- [Opérations, déploiements et SLO](docs/architecture/10_EXPLOITATION.md)
- [Console et parcours opérateur](docs/architecture/11_CONSOLE_OPERATEUR.md)
- [Interopérabilité et cas de référence](docs/architecture/12_INTEROPERABILITE_ET_CAS.md)
- [Architecture multilingue](docs/MULTILINGUE_ARCHITECTURE.md)
- [Consignes des assistants](AGENTS.md) · [État de réalisation](docs/statut/ETAT_REALISATION.md)

## Construire Konductor avec une IA

Le [kit d’implémentation](docs/implementation/00_START_HERE.md) transforme l’architecture en plan de codage complet : 48 tickets dépendants, structure des modules, signatures, schémas ABI et machines d’états, tables et transactions, algorithmes, fixtures et tests de qualification. Lire [AGENTS.md](AGENTS.md), choisir le premier ticket admissible du [backlog](docs/implementation/tracking/BACKLOG.json), mettre à jour [l’état de suivi](docs/implementation/tracking/STATE.json) après preuves réelles. Le kit demeure la référence de construction et d’acceptation pour le runtime ajouté.

## Identité et indépendance

Konductor s'inspire de LangGraph, CrewAI, AG2, MetaGPT, Microsoft Agent Framework, Nexussy, SwarmCraft et des principes de systems engineering. Il définit ses propres contrats de mission, run, workflow, state, tool, artifact et evidence. Un provider de modèles, un connecteur, une bibliothèque de graphe ou un moteur durable tiers ne constitue jamais l'autorité sur une mission.

Konductor peut être intégré à kOA sans remplacer Orgo (travail métier), Interaction Kernel (interopérabilité), Konfid (sécurité et autorité), diK (lexique et identités) ou Spek (réalisation éditoriale). Les interactions sont adaptables, versionnées, et ne sont jamais implicitement autorisées.

Les inspirations et sources sont documentées dans [ACKNOWLEDGEMENTS](ACKNOWLEDGEMENTS.md) et [Sources](docs/architecture/14_SOURCES.md). Les conceptions antérieures sont conservées sous [docs/historique](docs/historique/README.md).
