# 10 — Mode opératoire des IA de développement

## Contrat par session

L'IA de développement n'est pas un agent d'exécution Konductor. Elle travaille sous le mandat utilisateur dans son checkout. Elle ne confond pas sa permission d'éditer des sources avec les futures permissions de Konductor. Avant coder, lire AGENTS et les docs de tâche, inspecter repo, tests et branches réels. Ne pas fabriquer un plan à partir de dossiers imaginaires.

1. Vérifier modifications non commitées (relire et préserver celles du propriétaire), état des fichiers et choix techniques existants. Si code différent de la doc, relever écart et proposer adaptation compatible, ne pas supprimer.
2. Lire [BACKLOG](tracking/BACKLOG.json) et [STATE](tracking/STATE.json). Choisir Kxxx dont dépendances sont prouvées; une tâche peut être reprise IN_PROGRESS si preuves partielles et fichiers cohérents.
3. Faire un microplan : objectif, fichiers réels/cibles, interfaces, invariants, tests, contraintes, risques. Lire seulement les chapitres pertinents après référence.
4. Implémenter code fonctionnel et tests ; garder petit périmètre. Ne pas générer des dizaines de classes vides/placeholder. Ne pas écrire d'effets externes ni connecter un compte sans droit.
5. Lancer tests ciblés + régression, vérifier résultats et fichiers. Si test n'est pas exécutable, statut NOT_RUN et raison; pas de PASS supposé.
6. Mettre à jour STATE avec status, preuves, versions, next step; consigner ADR si décision; signaler limitations. Git commit seulement si mandat permet ; jamais push ni publication implicite.
7. Continuer vers prochain ticket admissible. Si blocker réel, chercher solution conforme et noter alternatives; demander décision uniquement si autorité, contrat propriétaire manquant ou choix irréversible nécessaire. Ne pas masquer un échec par modification de test contraignant.

## Tâches et états

TODO, IN_PROGRESS, BLOCKED, DONE. DONE nécessite preuve finale. Les status Q sont séparés: NOT_RUN, PASS, FAIL, SKIPPED. En cas de changement du code invalidant preuve, remettre tâche IN_PROGRESS/TODO et tests impactés NOT_RUN. Une tâche DONE ne vaut pas qualification production. Un profil optionnel disabled peut avoir statut BLOCKED/NOT_RUN sans affirmer qu'il est livré. Identifier précisément tous les écarts. STATE n'est pas source d'autorité du runtime.

## Handoff entre IA

À la fin d'une session, actualiser le STATE puis produire un handoff bref:
- révision de départ et arrivée, état Git, fichiers, task_id et objectif;
- contrats et decisions lus; modifications effectives, invariants maintenus;
- commandes/tests exécutés avec résultats et preuves, non-run et raison;
- problèmes, risques, unknowns et effets (s'il y en a), aucun secret;
- prochaine tâche éligible, point de reprise exact et commande de vérification.

Le prochain assistant relit STATE et checks réels avant poursuivre. Pas de perte d'autorité due à un prompt d'agent sortant. Pour tâches parallèles explicitement autorisées, utiliser branches/worktrees isolés, owner path exclusif, merge séquentiel, tests de frontière ; ne pas présumer un repo clean.

## Prompts réutilisables

Démarrage: « Lis AGENTS.md et docs/implementation/00_START_HERE.md. Inspecte le checkout, choisis le premier ticket admissible de BACKLOG.json; implémente réellement le ticket, ajoute et exécute les tests, mets à jour STATE.json et handoff. Continuer jusqu'à épuisement du mandat ou blocage réel, sans effet distant. »

Reprise: « Reprends depuis STATE et preuves réellement présentes. Vérifie leur correspondance à la révision actuelle, identifie les régressions, réalise le prochain ticket admissible. Ne pas repartir de zéro ni déclarer DONE sans tests. »

Contrôle indépendant: « Vérifie contre la référence normative et les Q associés, relance tests pertinents dans environnement isolé, explore les scénarios négatifs, consigne les écarts avec preuves. Ne modifie pas le périmètre ni le code durant l'évaluation sauf demande. »

## Invariants non négociables

Own kernel, single writer logique; no effect replay; intent avant dispatch et UNKNOWN sans retry aveugle; policy actuelle + exact approval; scopes non expansibles; budget atomique; données non fiables; preuves avant succès; state machine indépendante de locale. Ne jamais contourner une autorité parce que le code serait plus rapide.
