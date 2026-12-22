# 02 — Architecture système

**Référence normative — système cible v2.0.** Konductor est un plan de contrôle pour exécution IA durable : il transforme un mandat borné en travaux vérifiables. Il ne devient ni gestionnaire des tâches humaines de tout kOA, ni fournisseur de modèles, ni base de connaissances canonique, ni autorité d'identité.

## Composition : six plans + préoccupations transversales

```mermaid
flowchart TD
  U[Utilisateur ou application propriétaire] --> P[1 Protocol / admission]
  P --> K[2 Kernel / état durable]
  K --> W[3 Workflow / plan et transitions]
  W --> A[4 Agent / cognition et contexte]
  A --> W
  W --> K
  K --> T[5 Hands / effets médiés]
  T --> K
  K <--> M[6 Mémoire et artefacts]
  K --> O[Observabilité et contrôle opérateur]
  P --> S[Politique et autorité]
  K --> S
  T --> S
  M --> S
```

| Plan | Responsabilité exclusive | Contrats / refus |
|---|---|---|
| Protocol | Authentifier selon autorité configurée ; admission, idempotence client, exposition CLI/API/event stream | MissionEnvelope, CommandEnvelope ; rejeter identités non vérifiées, doublons contradictoires |
| Kernel | Source de vérité d'exécution, scheduler, budget, état, deadline, retries, commit, interruptions/fork | Run, Step, Checkpoint, RuntimeEvent ; seul writer logique |
| Workflow | Définir et valider transitions, plan, critères de fin, distribution/réparation | WorkflowSpec, TaskSpec, PlanRevision ; graphe versionné, sous-tâches bornées |
| Agent | Raisonnement, plan proposé, exécution cognitive, évaluation heuristique, contexte | ModelInvocation, AgentProposal, ContextPack ; aucune écriture autoritative |
| Hands | Registre, adaptateurs, exécution avec politique, secrets brokerés, sandbox, receipts | ToolSpec, EffectIntent, EffectReceipt ; aucune autorité tirée du prompt |
| Mémoire/artefacts | Persistance métier du run, objets référencés, mémoire de travail et candidats, projection Matrix | ArtifactRef, MemoryCandidate, EvidenceRef ; aucune promotion implicite |

Les fonctions transversales (sécurité/autorité, audit, observabilité, budgets, multilinguisme, évaluation et contrôle opérateur) ne constituent pas un septième domaine propriétaire des transitions. Les configurations peuvent être logiquement séparées sans imposer six microservices.

**Architecture logique** : modules en monolithe au départ. Le port Hands isole effectivement les processus exécutant du code arbitraire lorsqu'introduits. Passer à des workers/processus distants ou cellules seulement avec besoins mesurés. Le stockage relationnel du journal et des métadonnées n'est pas le stockage binaire des artefacts ni une base d'autorité kOA.

## Flux mission → preuve

1. Ingress vérifie le principal, l'identité de mission, le périmètre, les budgets, les versions contractuelles, les livrables, critères de réussite et les préférences linguistiques.
2. Admission calcule le mandat effectif (intersection des permissions du principal, workflow, outils, données, contexte et politique actuelle). Échec = refus ou clarification, jamais élargissement implicite.
3. Routage déterministe élimine les chemins illégaux. Choisit le chemin minimal. Pour les ambiguïtés un modèle propose un plan/routage parmi les options éligibles.
4. Workflow valide plan, dépendances, conflits, budgets, profondeur, transitions et critères. Noyau accepte une révision immuable et programme une tranche.
5. Agents spécialisés optionnels obtiennent un ContextPack minimal. Ils retournent des propositions, des références de preuves, des intentions outillées, une évaluation de progression et un résultat structuré.
6. Hands traite chaque intention avec droits, policy, validation de paramètres, risque, gate humain si requis, budget et receipt. Les effets réels sont isolés du rejeu.
7. Noyau valide écritures et entrées externes, commet l'état à une frontière cohérente, publie événements via outbox, matérialise Checkpoint/Matrix. Fan-in se fait sur les tâches attendues, selon stratégie déclarée.
8. Évaluation détermine réussite/échec/insuffisance d'évidence. Réparation ou replanification bornée si bénéfice attendu ; clarification ou arrêt sinon.
9. Finaliser références, provenance, qualité, statut, coûts, limites. Aucune publication ni mutation distante créée par le simple fait de finaliser.

## Travail dynamique sans abandon du contrôle

Le DAG de tâches d'une mission n'est pas nécessairement connu d'avance : un agent peut proposer une extension ou révision. Le workflow fixe la machine d'états des épisodes de travail, tandis que le DAG est un objet versionné validé. Ne pas confondre les boucles explicites du workflow et les cycles interdits dans le DAG d'une révision. Les éléments déjà commis restent historiques et ne sont pas recalculés silencieusement.

Composition : sous-workflow en sous-run avec identifiant, liens de causalité, enveloppe de capacité restreinte et obligations de résultat ; pas d'appel direct aux secrets, au scheduler ou à la DB. Les capacités annoncées par un agent ne donnent aucune autorité.

## Contrôle utilisateur

L'opérateur peut inspecter état, plan courant, branches, artefacts, coûts, blocages, sources et approvals ; demander pause, annulation, clarification, reprendre, ou créer un fork via commande autorisée. Le flux de présentation est informatif, non un canal de mutation. Les vues doivent afficher « inconnu / périmé / refusé / partiel » distinctement. Pas besoin d'une DevUI web dans la première preuve ; CLI ou vue structurée suffisante.

Une mission possède des paramètres explicites de langue/locale (interface, source, lexique, production). Ne jamais traduire les identifiants, codes de sécurité, contrats, montants ou décisions. Les exigences du document [Architecture multilingue](../MULTILINGUE_ARCHITECTURE.md) demeurent applicables.
