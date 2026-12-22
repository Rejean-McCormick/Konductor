# 01 — Décisions d'architecture

**Édition de référence v2.0.** L'architecture du noyau et de ses contrats est propre à Konductor. Les valeurs propres aux déploiements et les choix de bibliothèques sont laissés aux profils conformes, non aux agents. Les décisions ci-dessous définissent le système cible ; les réalisations et mesures restent séparées.

| ID | Décision normative | Justification et conséquence |
|---|---|---|
| A01 | Konductor est générique, autonome et intégrable à kOA. | Il ne possède pas le workflow métier d'Orgo ni l'autorité de Konfid. |
| A02 | Journal transactionnel des transitions comme autorité d'état ; checkpoints matérialisés ; ledger d'effets ; Matrix dérivée. | Reprise et audit sans deux sources concurrentes de vérité. |
| A03 | Kernel et ABI de contrats Konductor propres ; interfaces d'adaptation indépendantes. | Les bibliothèques tierces ou moteurs d'activité peuvent servir d'implémentation de ports si conformance prouvée, jamais devenir seconde autorité. |
| A04 | Modèles, outils et agents distants non fiables par défaut ; médiation systématique, aucune permission implicite. | L'autorisation ne dépend pas de l'identité d'un rôle ou du texte généré. |
| A05 | Agentivité graduée D0–D4 et complexité minimale. | Un système simple et mesurable peut être préféré à un swarm ; exigences de qualité constantes. |
| A06 | Ports d'intégration versionnés ; pas de dépendance obligatoire kOA. | Chaque système propriétaire conserve sa source de vérité ; pin et test de conformité avant connexion réelle. |
| A07 | Architecture modulaire, runtime logique unique par run, stockage transactionnel et immutable blob store. | Le déploiement local peut utiliser des adaptateurs embarqués ; le profil partagé requiert une persistance multi-worker qualifiée. Le choix technique est un profil, pas un changement d'architecture. |
| A08 | Effet intent/receipt, clé idempotente, UNKNOWN et réconciliation obligatoires. | Exactly-once externe n'est garanti que si le service cible le permet et a été qualifié ; no retry aveugle. |
| A09 | Plans et artefacts versionnés, mutations par commandes validées. | Historique préservé, branches isolées, aucun changement direct du state par un agent. |
| A10 | Modèles et outils passent par un registre de capacités, disponibilité et politique. | Le fallback ne contourne ni droits, ni budgets, ni restrictions d'export. |
| A11 | ContextPack minimal, provenance et admission gouvernée des connaissances. | Un souvenir ou document n'est pas une nouvelle consigne de système. |
| A12 | Validation déterministe des critères durs, évaluation bornée des critères subjectifs. | Le critic conseille ; le noyau clôt seulement selon un verdict admissible et des preuves. |
| A13 | Observabilité dérivée, redaction et contrôles par tenant. | Les logs de diagnostic ne donnent ni état autoritatif ni permission ; rétention distincte. |
| A14 | Rejeu, reprise, fork simulé, fork réel, nouvelle exécution sont des modes distincts. | Aucun effet réel déclenché par replay ; nouvelles opérations en branche live. |
| A15 | Interopérabilité HTTP/API locale, MCP/A2A derrière adaptateurs, IK selon contrat propriétaire. | Les formats externes ne sont pas des contrats natifs d'autorité. |
| A16 | Multilinguisme transversal, IDs et règles invariants. | Pas de traduction utilisée comme preuve d'identité ou authorization. |
| A17 | Extension et optimisation par version, qualification et promotion contrôlée. | Aucun apprentissage en production ne modifie les droits ou contrats automatiquement. |
| A18 | Déploiements et versions compatibles via migrations explicites, test et rollback opérationnel. | Aucun run historique ne change de sémantique silencieusement. |

## Critère de conformité d'une dépendance

Une bibliothèque ou un moteur tiers ne peut être introduit dans un plan fonctionnel que si son port peut être remplacé, si ses licences et versions sont connues, et si les tests normatifs concernés (durabilité, isolation, effet, budgets, annulation, versions, preuve) passent. Le noyau Konductor conserve la sémantique de mission, mandat, décision, état, plan et ledger ; il n'y a pas de dual-write autoritatif avec un moteur externe. Si aucun composant ne satisfait ces conditions, le port reçoit une implémentation native.

## Évolution d'une décision

Chaque modification possède un ADR identifiant : décision remplacée, motif, alternatives, impacts révision et migration, risques et tests, propriétaire approbateur, état et date. Aucune mise à jour automatique d'une dépendance ne peut altérer un contrat de sécurité ou un pin propriétaire.
