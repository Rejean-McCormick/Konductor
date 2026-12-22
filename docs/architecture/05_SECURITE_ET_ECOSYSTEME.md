# 05 — Sécurité, autorité et écosystème kOA

**Référence normative — système cible v2.0.** Les documents des autres dépôts fournissent les frontières de responsabilité, pas un droit d'accès ni une garantie d'intégration.

## Mandat et pouvoirs

Konductor ne crée pas d'identité métier ni de permission. Un RunMandate contient principal authentifié (humain + workload quand applicable), tenant/project scope, mission, ressources accessibles, capacités utilisables, finalité, destinataires externes autorisés, restrictions de données, plafond de risque et budgets. Une délégation est intersection stricte du mandat parent et du contrat enfant ; aucun élargissement, même proposé par un agent supérieur. La classification d'un outil statique ne suffit pas : analyser ressource, données, destination, sensibilité, effet agrégé et réversibilité.

| Classe indicative | Exemple | Traitement normatif |
|---|---|---|
| R0 | Lecture locale autorisée non sensible | Policy, scope et audit ; humain non systématique |
| R1 | Écriture de brouillon dans sandbox dédiée | Policy, réversibilité et audit ; promotion distincte |
| R2 | Écriture externe réversible ou export sensible | Gate approuvé ou policy explicite spécifique autorisant précisément une classe bornée |
| R3 | Effet irréversible, publication, modification privilégiée | Approbation explicite fraîche, éventuellement quorum selon policy propriétaire ; désactivé dans les profils qui ne sont pas qualifiés pour ce niveau |
| FORBIDDEN | Hors mandat, tentative d'exfiltration, secrets bruts, outil non enregistré | Refus, trace, escalade sécurité si applicable ; approbation ordinaire ne lève pas l'interdiction |

Une lecture/export confidentiel peut être de haut risque même sans mutation. En cas de doute, classifier plus haut ou refuser. Pas de contournement par outil générique, shell, agent distant ou sous-workflow.

## Médiation et approbation

Gates à l'admission, à la lecture des sources sensibles, lors du choix moteur externe, à la proposition, au dispatch et aux écritures/promotion. Les contrôles d'accès côté ressource restent en vigueur. Les opérations de sécurité sont définies par codes stables, pas par prose. En production avec Konfid, une autorité changeante doit être consultée selon contrat propriétaire, échec d'autorité = fail-closed pour actions dépendantes.

L'ApprovalRequest lie exactement run, tenant, auteur et workload, rôle du réviseur, opération, digest canonique des paramètres, cible, outil/version, version de policy, échéance et risque. ApprovalDecision porte identité vérifiée, décision, justification, heure et binding. Pas de self-approval implicite, de réutilisation sur nouvelle cible, de changement de paramètres après validation ni d'extension de droits. Déduplication et consommation atomique selon politique, révocation et nouvelle décision en présence d'un changement matériel. Vérifier à nouveau au dispatch. Une résolution d'interrupt n'est pas forcément une approbation. Les opérateurs ne doivent pas avoir accès aux secrets dans l'UI ou les prompts.

## Exécution des outils

Registre par identifiant stable/version, schema d'entrée/sortie, propriétaire, risque, capability, dépendances, contrat d'idempotence/réconciliation, classes données, restrictions réseau et sandbox. Exposer uniquement les outils éligibles et leurs schémas pertinents. Le wrapper générique execute(name,input) est facultatif ; il n'est pas plus sûr intrinsèquement. Ne jamais concaténer arguments dans shell, requêtes SQL ou chemins ; valider schémas et canonicaliser avec limites. Rejeter champs réservés fournis par le modèle plutôt que fusion silencieuse. Injecter identité et secret handle hors arguments du modèle, au dernier moment, selon destination et TTL.

Un worktree limite les collisions, n'est pas une sandbox. Exécution de code arbitraire seulement après isolation effective : processus/OS ou environnement éphémère approprié, limites ressources, filesystem minimal, réseau deny-default, secrets brokerés, chemins sûrs, suppression après fin, journalisation filtrée. Les résultats/outils tiers et métadonnées de découverte non fiables sont données à valider. Ne pas autoriser un serveur/outil découvert sans pin, identité, examen de schema et policy. Pas de token passthrough. Les connecteurs contrôlent audience et destination. L'interopérabilité MCP/A2A est optionnelle et ne contourne pas la médiation locale.

## Frontières propriétaires

| Système | Responsabilité observée dans l'export | Contrat de frontière cible ; hors périmètre de Konductor |
|---|---|---|
| Interaction Kernel (IK) | Protocole d'interopérabilité, schémas/profiles, admission et handoff ; pas de stockage opérationnel | Adapter des commandes/résultats/références selon profil épinglé adopté ; Konductor garde son état local ; aucun nouveau profil présumé actif |
| Orgo | Propriétaire du travail métier : Cases, Tasks, Workflows, Signals, règles et UI métier | Orgo peut demander un travail IA borné ; Konductor suit son run technique et rend un receipt/résultat. Ne crée ni ne ferme Case/Task métier sans autorisation/API Orgo ; Orgo orchestre ses missions |
| Konfid | Plan de contrôle sécurité ; identité liée, grants, politiques, risque, confinement et décisions | Port de policy/approval, vérifications de fraîcheur et scope, evidence ref. Pas de superadmin, d'IdP ou de policy runtime kOA dupliqué |
| diK / Kristal | Résolution lexicale et identités selon leurs contrats | Référence identité/révision/langue/provenance/droits ; pas de dictionnaire canonique concurrent ; adaptateur seulement où requis |
| Spek | Registres et recettes de réalisation documentaire/éditoriale | Mission de préparation et vérification ; Spek reste propriétaire de ses recettes, moteurs et décisions ; règle de publication distincte |
| Katalyse | Workbench de recherche/innovation spécialisé | Candidat optionnel de capacité métier via contrat propriétaire, ne remplace pas ses Studios ni décisions d'admission |
| Konnaxion | Collaboration et contexte/domaines propriétaires | Recevoir contexte autorisé et restituer des références ; ne pas changer son état sans contrat |

Konfid et Orgo : l'interface humaine possède son propre processus ; le kernel attend un résultat validé lié au digest exact. Si Konfid décide selon la policy kOA, un vote Orgo ne constitue pas une autorisation autonome. L'interruption doit permettre refus/expiration. La sécurité Konductor reste une fonction de médiation locale même lorsque l'autorité est déléguée à un système propriétaire externe.

Intégration progressive : (1) simulateur et fixtures; (2) cartographie producteur/consommateur, schema, version et permission ; (3) accord du propriétaire, contrat et pins exacts ; (4) tests de conformité indépendants ; (5) test de bout en bout sous environnement et mandat explicitement autorisés. La qualification et les autorisations opérationnelles sont distinctes des contrats d’architecture.

## Données, preuves, exploitation

Rétention selon type et classification, minimiser avant journalisation, payloads sensibles externalisés et filtrés. Autorisation à chaque lecture y compris artefact/stream/trace, isolation de tenants dans stockage, index, cache, files et workers. Jamais indexer des données sans scope. Journaux append-only pour intégrité opérationnelle, pas une excuse de conservation illimitée : digests et tombstones non sensibles selon politique, suppression du contenu et dérivés ou chiffrement avec destruction de clé si autorisée. Les reçus nécessaires à la réconciliation restent protégés conformément à la rétention ; expliciter limites de replay. Pas de données privées dans traces tierces par défaut ; labels métriques à cardinalité bornée et sans secrets. Audit exporté seulement via contrat autorisé.

Threat matrix à qualifier : injection directe/indirecte, outil modifié, exécution hors périmètre, délégation expansive, lecture tenant voisin, approbation réutilisée, changement policy entre validation et dispatch, double mutation, citation inventée, poisoning mémoire, panne relay, worker stale, dépassement budget concurrent, corruption checksum. Chaque risque doit avoir un test négatif et une preuve corrélée.
