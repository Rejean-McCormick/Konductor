# 12 — Interopérabilité et cas de référence

## Principe d'adaptation

Le contrat natif Konductor n'est pas remplacé par un protocole externe. Pour chaque intégration, le registre décrit propriétaire, objectif, versions et pins, transport, identité, scopes et authority, mapping d'inputs/outputs, références d'artefacts, erreurs, capacités d'idempotence et réconciliation, rétention/export et suite de tests. Une intégration non qualifiée reste désactivée. Les adaptateurs ne sont pas autorisés à accorder des droits ni à écrire le journal directement.

| Intégration | Entrée | Sortie | Règle d'autorité |
|---|---|---|---|
| IK | records/profiles adoptés, demande authentifiée | receipt et références selon mapping | IK transporte ; Konductor possède son run |
| Orgo | tâche métier et mandat borné | état d'exécution, livrable et preuves | Orgo seul change son Case/Task/Workflow selon règles métier |
| Konfid / policy | demande de décision, identity/context refs | décision signée/scoped, TTL, policy rev | Konductor applique fail-closed ; les rôles d'agents n'accordent pas les grants |
| diK / Kristal | identité/révision/locale et policy | libellé/résolution avec provenance | propriétaire sémantique externe intact |
| Spek | recette versionnée et entrées autorisées | artefact préparé et verdict | publication et qualification Spek distinctes |
| MCP | ToolSpec adapté d'un serveur approuvé et épinglé | résultat qualifié via Hands | pas d'autorité implicite par discovery ni token passthrough |
| A2A | capacité distante et TaskSpec restreint | status/ArtifactRefs/receipt | pas d'extension du mandat ; le peer est une dépendance non fiable |
| Provider modèle | ModelInvocation et contexte autorisé | résultat, usage et erreurs | aucune action externe automatique à partir de la sortie |

Une source distante peut déclarer avoir terminé une tâche, mais l'observation n'est pas preuve de succès business. Validation du receipt et des critères avant transition. Le peer peut recevoir seulement le mandat délégué, jamais les secrets du parent. La résiliation d'une connexion distante peut laisser un effet UNKNOWN. Les schémas spécifiques et versions sont gouvernés par leurs propriétaires ; la référence ne prétend pas qu'un pin est adopté automatiquement.

## Cas 1 — Audit documentaire local

Mandat : analyser un snapshot sélectionné, aucun réseau ni modification, rapport de trois lacunes étayées. Le kernel admet scope read-only, budget et locale fr-CA. D0 inventorie chemins et hashes ; D1/D2 propose les observations ; fan-out optionnel D4 pour vérification indépendante lorsque le volume et budget le justifient. Les sorties sont des EvidenceRefs, pas des affirmations libres. Le critic contrôle présence des sources, citations et distinction constat/proposition. Finalizer produit rapport versionné et Manifest. Si fichier manquant, verdict partiel avec lacune. Aucune déclaration de qualification sans tests.

## Cas 2 — Recherche adaptative

Une demande impose sources autorisées, critères de fraîcheur, budget et langue de synthèse. L'agent D3 élabore sous-tâches, les soumet au Kernel puis cherche via Hands en lecture, enregistre sources. Si données contradictoires, replan ciblé ; sinon finalise sans agents supplémentaires. D4 n'est utilisé que si couverture et spécialités le justifient. Les hypothèses et conflits sont visibles. Une tentative d'export sensible ou d'instruction malveillante depuis une page est refusée par la médiation.

## Cas 3 — Livraison logicielle

Le workflow réserve une sandbox par tâche, worktree pour séparer les patchs, scope de fichiers et outils autorisés. Les spécialistes produisent patchs et tests, sans merger ni déployer. Les résultats sont associés au commit d'origine. Agrégateur contrôle chevauchements, construit candidat, merge sérialisé avec revue ; conflits déclenchent réparation bornée. Les tests, statuts et révisions constituent les preuves. Push, publication et déploiement sont des effets distincts avec autorisations séparées. Un travailtree ne dispense jamais de l'isolation réelle.

## Cas 4 — Tâche Orgo avec autorité Konfid

1. Orgo transmet un mandat métier borné selon un profil IK effectivement adopté.
2. Konductor valide identité, scope, versions et cible ; crée un run technique.
3. Konfid/policy décide à partir du contexte authentifié. Une autorisation à la lecture ne permet pas export ou mutation.
4. Un outil propose effet externe ; l'approval gate lie digest exact. En cas de décision acceptée et fraîche, Hands dispatch.
5. Si timeout après dispatch, ledger UNKNOWN ; aucune répétition aveugle. Réconciliation par ref/clé ou intervention de l'autorité.
6. Konductor retourne receipt et preuves via adaptateur ; Orgo décide de son état métier. Refus et PARTIAL transmis comme tels.

Aucun des systèmes n'écrit dans le store mutable de l'autre. Un message relay peut être livré en double ; consumer déduplique. La finalisation de Konductor ne ferme pas automatiquement un Case Orgo.

## Cas 5 — Réalisation documentaire multilingue

Mission référence concepts/identités et révisions, locale demandée et locale de source indépendantes. Konductor délègue résolution lexicale diK via le contrat propriétaire, distingue exact, variante autorisée, repli anglais affiché, ressource indisponible, refus et absence réelle. Une chaîne de texte générée n'est pas une traduction certifiée. Spek reçoit la recette et artefacts autorisés ; les résultats sont versionnés, vérifiés selon critères linguistiques applicables, et ne sont pas publiés implicitement. Un changement de langue ne change pas mandat, droits, identité ou critères machine.

## Cas 6 — Reprise après panne

Le run a commité jusqu'à séquence 14, tâche T attendait un effet. Un receipt est reçu puis le worker meurt avant checkpoint. Au redémarrage, l'état se reconstruit jusqu'à 14, le ledger retrouve le receipt et le Kernel accepte les écritures admissibles puis commite la suite sans redéclencher l'effet. Si receipt absent, réconciliation, et UNKNOWN visible. Le replay de 1 à 14 n'effectue aucun appel externe. Un fork simulation reprend la branche 14 avec fake tools et nouveau run ID. Une branche live nécessite nouveau mandat et gate.

Ces cas constituent des scénarios de comportement cible, pas des résultats exécutés. Leur qualification s'appuie sur la [matrice des contrats et tests](06_CONTRATS_ET_QUALIFICATION.md).
