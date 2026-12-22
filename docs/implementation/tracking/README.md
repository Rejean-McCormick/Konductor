# Suivi de réalisation pour les IA

- BACKLOG.json = spécification stable des tâches K001–K048. Les chemins read_docs sont relatifs à docs/implementation, et target_paths relatifs à la racine du dépôt.
- STATE.json = état mutable hors runtime, initialisé TODO/NOT_RUN. Révision null tant que checkout non vérifié.
- QUALIFICATION_MAP.json = traçabilité des Q01–Q40 ; les chemins test_target sont attendus, pas présents.

Une IA doit lire les feuilles de tâche, vérifier la révision réelle et mettre à jour STATE après réalisation/tests. Aucune tâche ne devient DONE par simple génération de fichier. Si une preuve échoue, marquer FAIL ou BLOCKED/IN_PROGRESS et donner le prochain pas.

Les preuves se conservent dans docs/evidence/ ou rapport de test référencé (digest, commande, environment, révision, résultat). Ne jamais stocker secrets. Les qualifications live ne sont pas autorisées par la présence du backlog.
