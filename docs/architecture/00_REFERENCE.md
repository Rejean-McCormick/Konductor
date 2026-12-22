# Konductor — référence normative v2.0

**Édition de référence : 21 décembre 2026.** Cette documentation décrit le système Konductor complet, indépendamment de la phase d'implémentation. La convention est prescriptive : « fait », « possède », « doit » décrivent la cible contractuelle. Le statut réel du code, des tests et des déploiements se trouve exclusivement dans [État de réalisation](../statut/ETAT_REALISATION.md).

## Hiérarchie documentaire

1. Contrats propriétaires, politiques de sécurité et interfaces externes effectivement adoptées.
2. La référence d'architecture v2.0 (ce répertoire), avec le [contrat multilingue](../MULTILINGUE_ARCHITECTURE.md) pour toute dimension linguistique.
3. Spécifications machine et profils d'implémentation versionnés conformes à la référence.
4. Guides d'utilisation, cas et exemples (informatifs sauf exigences expressément qualifiées).
5. Archives historiques et sources d'inspiration (informatives, jamais autorisations).

En cas de contradiction entre chapitres, appliquer la règle la plus stricte pour la sécurité et documenter une révision de contrat avant réalisation ; aucune ambiguïté ne doit être résolue par un agent seul.

## Corpus de référence

| Chapitre | Responsabilité |
|---|---|
| [01 — Décisions d'architecture](01_DECISIONS_ARCHITECTURE.md) | Invariants et décisions structurantes |
| [02 — Architecture système](02_ARCHITECTURE.md) | Six plans, responsabilités et cycle d'une mission |
| [03 — Runtime durable](03_RUNTIME_DURABLE.md) | États, journal, scheduling, concurrence, effets, reprise |
| [04 — Agentivité et qualité](04_AGENTIVITE_ET_QUALITE.md) | Modes D0–D4, raisonnement, délégation, évaluation |
| [05 — Sécurité et écosystème](05_SECURITE_ET_ECOSYSTEME.md) | Mandat, droits, médiation, frontières |
| [06 — Contrats et qualification](06_CONTRATS_ET_QUALIFICATION.md) | Types, preuve et invariants de test |
| [07 — Protocol et contrats](07_PROTOCOL_ET_CONTRATS.md) | Enveloppes, identifiants, API, erreurs, événements |
| [08 — Workflows et extension](08_WORKFLOWS_ET_EXTENSION.md) | Compilation, catalogue, SDK et ports |
| [09 — Données et modèles](09_DONNEES_ET_MODELES.md) | Persistance, artefacts, contexte et mémoire |
| [10 — Exploitation](10_EXPLOITATION.md) | Déploiement, disponibilité, observabilité, incidents |
| [11 — Console opérateur](11_CONSOLE_OPERATEUR.md) | Pilotage, approval, replay, fork et supervision |
| [12 — Interopérabilité et cas](12_INTEROPERABILITE_ET_CAS.md) | Cycle complet et frontières d'intégration |
| [13 — Plan de réalisation](13_PLAN_REALISATION.md) | Séquence de construction et qualification, hors norme fonctionnelle |
| [14 — Sources](14_SOURCES.md) | Provenance et références |
| [15 — Glossaire](15_GLOSSAIRE.md) | Terminologie et statuts |

## Principes inviolables

- Les modèles proposent ; les contrats et le Kernel décident.
- Un mandat authentifié ne s'étend jamais par délégation ou mémoire.
- Une transition n'est réelle qu'une fois commitée ; une conséquence externe n'est confirmée que par un receipt.
- Le rejeu d'un historique est dépourvu d'effets ; le fork live nécessite une nouvelle autorisation.
- Le contexte, les données externes et les sorties modèles sont non fiables en tant qu'instructions.
- Succès = preuves et critères satisfaits, jamais simple absence d'erreur.
- La langue est une représentation ; les identités, droits, révisions et états sont stables.
- L'architecture est indépendante des langages de programmation, fournisseurs, infrastructures et frameworks.

## Portée de la référence

L'édition v2.0 fixe l'architecture propre à Konductor, les comportements observables et les garanties à qualifier. Elle n'est ni une certification, ni une permission d'effectuer une action distante. Un changement de paradigme, d'autorité, d'état ou de contrat nécessite une décision versionnée. Les profils de déploiement précisent les valeurs de quotas, SLO, rétention, clés et fournisseurs selon leur contexte, sans affaiblir les invariants.

## Réalisation pour une IA

Le [kit d’implémentation](../implementation/00_START_HERE.md) est une déclinaison de cette référence en contrats structuraux, transactions, algorithmes, backlog et scénarios de test. En cas d'écart, la référence normative et les règles propriétaires prévalent. Le kit est documenté séparément de l’état réel et n’atteste pas l’existence du code.
