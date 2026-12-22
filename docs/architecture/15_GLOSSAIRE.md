# 15 — Glossaire normatif

| Terme machine | Sens |
|---|---|
| Mission | Demande métier avec objectif, entrées, contraintes, critères et budget |
| Mandate | Ensemble effectif d'autorités calculé à l'admission et revérifié ; non expansible lors de la délégation |
| Thread | Regroupement de runs liés ; pas un état global mutable |
| Run | Exécution identifiée, manifeste figé, mandat, état et journal |
| Workflow | Contrat versionné de graphe, transitions, critères, politiques et sorties |
| PlanRevision | Révision immuable du DAG des tâches et dépendances |
| Task | Unité logique de travail avec contrat et résultat |
| Step | Activation logique du nœud dans un run ; plusieurs tentatives possibles |
| Attempt | Tentative avec lease et fence ; ne possède pas le state |
| Channel | Champ d'état déclaré, type, access, durability, writer mode et reducer |
| Reducer | Fonction pure de fusion déclarée et versionnée |
| Commit | Transaction autoritative du changement d'état |
| Pending write | Résultat validé durable, pas encore commité comme état |
| Journal | Historique des transitions autoritatives, ordonné par run |
| Checkpoint | Matérialisation immutable d'un préfixe du journal |
| Matrix | Projection opérationnelle reconstruisible avec watermark |
| Event | Observation ou transition structurée, typée et versionnée |
| Outbox | Événement destiné au relay, écrit atomiquement avec transition |
| Lease / Fencing token | Droit temporel de tentative et numéro monotone empêchant commit stale |
| Agent | Worker cognitif borné, émet propositions |
| AgentSpec | Contrat de rôle/capacité, I/O, policy, budget, scope et version |
| Capability | Fonction exécutive annoncée par registre, autorisée distinctement |
| ContextPack | Vue minimale et traçable fournie à modèle/agent |
| ModelInvocation | Activité nondéterministe, entrée et résultat enregistrés |
| ToolSpec | Contrat d'outil, input/output, risque, idempotence, scope et policy |
| EffectIntent | Intention immuable d'effet, durable avant dispatch |
| EffectReceipt | Observation qualifiée d'un effet ou de son absence/incertitude |
| Effect ledger | Source de vérité des opérations externes observées ; indépendante du statut terminal d'un run |
| Interrupt | Condition persistée (approval, information, dépendance, pause) avant reprise |
| Approval | Décision d'autorité liée aux paramètres exacts, cible, principal et échéance |
| Artifact | Produit durable d'une tâche, contenu versionné immutable |
| EvidenceRef | Référence d'une observation vérifiable, provenance, révision et limite |
| AcceptanceSpec | Critères, contraintes, preuve, méthode, seuils et règles de fin |
| Verdict | Résultat d'évaluation ACCEPT, REPAIR, REJECT ou INSUFFICIENT_EVIDENCE |
| MemoryCandidate | Information proposée à admission durable, pas vérité ou permission |
| Replay | Reconstruction historique à partir du journal, zéro invocation réelle ni effet |
| Resume | Continuation du run depuis dernier commit, avec pending et ledger |
| Fork | Nouvelle branche d'exécution depuis checkpoint, simulation par défaut |
| Rerun | Nouvelle mission apparentée, sans héritage implicite d'autorité |
| Reconciliation | Résoudre un effet ambigu par evidence vérifiable |
| Compensation | Nouvel effet autorisé pour atténuer une conséquence ; pas un undo garanti |
| Scope | Portée tenant/projet/ressource/action/destination autorisée |
| Provenance | Origine, version, source, conditions et méthode d'observation |

## États et distinctions

- Run : ADMITTED, READY, RUNNING, WAITING, CANCEL_REQUESTED, SUCCEEDED, PARTIAL, FAILED, CANCELLED.
- WAITING reason : APPROVAL, CLARIFICATION, RETRY, DEPENDENCY, RECONCILIATION, PAUSE.
- Effet : intent status RECORDED, AUTHORIZED, DISPATCHED, DENIED ou observations CONFIRMED, FAILED_NO_EFFECT, UNKNOWN. Une réussite de run ne découle pas d'un seul receipt.
- Artifact : DRAFT, REVIEW_READY, REVISION_REQUIRED, APPROVED, LOCKED, SUPERSEDED, REJECTED, REVOKED.
- Mémoire : CANDIDATE, VERIFIED, REJECTED, ADMITTED, SUPERSEDED, REVOKED, EXPIRED.
- Les statuts machine sont des codes ; leurs labels localisés n'ont aucune conséquence sur la transition.
- Architecture normative, implémentation, preuve et autorisation de production représentent quatre dimensions différentes.
