# ADR 0001 — Première réalisation massive

**État : implementation initiale, non qualifiée.** La priorité explicitement demandée est l'écriture du code, avant la campagne de test.

- Python 3.12, stdlib + JSON Schema pour l'ABI, SQLite en local, port PostgreSQL optionnel.
- Kernel natif, transactions relationnelles et journal de snapshots/preuves chaînées, projection Matrix. La reconstruction historique vérifie/restitue les snapshots enregistrés ; le rejeu fin des reducers à partir de deltas reste une exigence de qualification.
- Workflow initial documentaire, registre de DAG, fan-out/fan-in par vagues, plan extension contrôlé en Local. Modèle et effet simulés par défaut ; pas de réseau.
- Console initiale HTML/CSS/JS plutôt que toolchain React, API FastAPI optionnelle.
- Intégrations externes : frontières concrètes, pin et adaptateur générique ; aucun contrat propriétaire absent inventé. Provider distant, OIDC, PostgreSQL, sandbox et profils de production nécessitent configuration et tests réels et ne sont pas activés par le runtime local.
- Les versions de dépendance ne sont pas lockées de manière reproductible dans ce lot ; créer locks validés lors de la phase de tests.
