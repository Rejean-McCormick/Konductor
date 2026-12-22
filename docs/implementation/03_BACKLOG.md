# 03 — Backlog complet de construction

**48 tickets exécutables, initialement TODO.** Les chemins sont cibles, chaque ticket possède des critères et références machine dans [BACKLOG.json](tracking/BACKLOG.json). Suivre les dépendances; la qualification finale d’un profil ne rend pas une intégration facultative active. K041–K043 peuvent rester BLOCKED ou désactivés si contrats propriétaires/permission absents, sans fabriquer de statut.

| ID | Tâche | Prérequis | Qualification |
|---|---|---|---|
| K001 | Bootstrap du dépôt et ADR de pile | — | bootstrap |
| K002 | Architecture modulaire et ports | K001 | bootstrap |
| K003 | Identifiants, canonicalisation et erreurs | K002 | Q21, Q28 |
| K004 | ABI typée et schemas distribués | K003 | Q02, Q22, Q28 |
| K005 | Machines d'état et gardes pures | K004 | Q02, Q18, Q19, Q40 |
| K006 | Configuration, fakes et contrôles de profil | K004 | bootstrap |
| K007 | SQLite et migrations initiales | K004, K005, K006 | Q03, Q05, Q16 |
| K008 | Journal et checkpoints | K007 | Q05, Q06 |
| K009 | Admission et idempotence commandes | K008, K006 | Q09, Q16, Q22, Q23 |
| K010 | Workflow compiler et catalogue | K004, K005 | Q02, Q23, Q33 |
| K011 | Channels et reducers | K008, K010 | Q03, Q04 |
| K012 | Plan et DAG initial | K009, K010 | Q02, Q11, Q23 |
| K013 | Budget et réservations atomiques | K007, K009, K012 | Q11, Q12 |
| K014 | Scheduler, leases, fencing | K012, K013 | Q10, Q11, Q12, Q30 |
| K015 | Node execution et pending writes | K014, K011 | Q01, Q02, Q04, Q05, Q25 |
| K016 | Interruptions et reprise ciblée | K015 | Q05, Q12, Q13 |
| K017 | Replay historique sans effet | K015, K016 | Q06, Q23 |
| K018 | Fork et nouvelle exécution | K017 | Q07 |
| K019 | Annulation et retry borné | K014, K016 | Q10, Q12, Q19 |
| K020 | Projection Matrix et outbox | K015 | Q09, Q25 |
| K021 | Tool registry et médiation | K004, K009, K015 | Q15, Q22, Q33 |
| K022 | Approval et autorité fraîche | K016, K021 | Q13, Q14, Q31 |
| K023 | Effect ledger et dispatch durable | K021, K022, K019 | Q08, Q14, Q19 |
| K024 | Réconciliation et compensation | K023, K017 | Q08, Q19, Q40 |
| K025 | Artefacts et preuves | K008, K009 | Q16, Q17 |
| K026 | Gateway modèles et faux provider | K013, K021, K025 | Q12, Q24, Q38 |
| K027 | ContextPack builder et provenance | K025, K026 | Q15, Q16, Q21, Q24 |
| K028 | Agent registry et propositions typées | K026, K027, K010 | Q02, Q15, Q23 |
| K029 | Routage adaptatif D0–D3 | K028, K012, K015 | Q02, Q12, Q38 |
| K030 | Plans dynamiques et D4 handoffs | K029, K013 | Q04, Q11, Q15 |
| K031 | Évaluateurs et critères durs | K025, K028 | Q18, Q25, Q38 |
| K032 | Réparation et finalisation | K031, K029, K030, K024 | Q01, Q12, Q18, Q25 |
| K033 | Mémoire candidate et retrieval | K025, K027, K031 | Q15, Q16, Q34 |
| K034 | Rétention, purge et redaction | K033, K020 | Q20, Q34, Q39 |
| K035 | API HTTP et authentication local-sim | K009, K016, K018, K022, K024, K025, K032 | Q09, Q16, Q21, Q27 |
| K036 | CLI et SDK client | K035 | Q21, Q27 |
| K037 | Console opérateur | K035, K020 | Q27, Q35 |
| K038 | Pilote vertical et benchmark local | K032, K034, K036, K037, K017, K018, K020 | Q01, Q05, Q06, Q07, Q08, Q17, Q18, Q21, Q38 |
| K039 | PostgreSQL et isolation TEAM | K038, K007, K013, K014 | Q03, Q04, Q05, Q10, Q11, Q16, Q30 |
| K040 | Isolation réelle Hands et credentials | K038, K024 | Q15, Q22, Q31, Q32, Q39 |
| K041 | IK, Orgo et Konfid ports propriétaires | K039, K022, K035 | Q26, Q31 |
| K042 | diK et Spek ports propriétaires | K041, K027, K025 | Q21, Q26 |
| K043 | MCP et A2A adaptateurs facultatifs | K040, K021, K024 | Q15, Q26, Q33 |
| K044 | Exploitation : auth, télémétrie et health | K039, K040, K020, K035 | Q30, Q31, Q37, Q39 |
| K045 | Backups, DR et version migration | K039, K034, K044 | Q29, Q36, Q40 |
| K046 | Enterprise/cell et performance | K044, K045 | Q30, Q37, Q38 |
| K047 | Registry promotion et CI/release | K038, K044 | Q28, Q33, Q36, Q38 |
| K048 | Qualification finale par profil et documentation d'utilisation | K038, K039, K040, K044, K045, K046, K047 | Q01, Q02, Q03, Q04, Q05, Q06, Q07, Q08, Q09, Q10, Q11, Q12, Q13, Q14, Q15, Q16, Q17, Q18, Q19, Q20, Q21, Q22, Q23, Q24, Q25, Q26, Q27, Q28, Q29, Q30, Q31, Q32, Q33, Q34, Q35, Q36, Q37, Q38, Q39, Q40 |

## Tickets et critères

Les détails complets font foi dans le JSON. Chemin critique: K001 → contrats → SQLite/journal → Kernel → durabilité/Hands → cognition/artefacts → API/pilote → profils partagés et qualification. Pour toute tâche, livrer de vrais fichiers, tests et preuves, puis mettre à jour [STATE](tracking/STATE.json).

K048 n’active pas les intégrations optionnelles; seuls profils et capacités effectivement qualifiés peuvent être annoncés. Une tâche owner-specific bloquée n’empêche pas la qualification d’un profil qui l’exclut explicitement.
