# Contexte IA — Konductor

Konductor est un moteur agentique durable, adaptatif et gouverné possédant sa propre sémantique du noyau. Les six plans fonctionnels et leurs responsabilités sont normatifs ; les adaptateurs peuvent varier. Le but est le travail vérifiable, pas l'autonomie non bornée.

## Frontières d'autorité

- Agent : propose, évalue, produit ; ne commite jamais l'état global.
- Workflow : transitions admissibles ; ne contourne pas policy, budgets ou receipts.
- Kernel : seul writer logique des transitions, mandat et journal.
- Hands : médiation des interactions externes ; intent/receipt et UNKNOWN.
- Matrix, traces, mémoire et contexte : projections ou données ; aucune autorité sur droits.
- Systèmes voisins : propriétaires de leurs modèles, politiques, données et tâches ; intégration par contrat adapté.
- Multilinguisme : représentation distincte de l'identité ; ne pas inventer de traduction ou connaissance canonique.

## Pratique

Cartographier producteur, consommateur, contrat/version et permissions avant modifier une frontière. Respecter les critères de qualification de la référence ; si une source manque, indiquer absence ou non vérifié. Le dépôt d'architecture peut décrire le produit complet sans code présent : vérifier le checkout et [État de réalisation](../statut/ETAT_REALISATION.md) avant toute revendication d'implémentation, test ou déploiement.

Les agents ne doivent pas substituer un framework à l'architecture propre de Konductor. Toute dépendance est un composant de port et doit passer les tests de contrat. Toute évolution s'inscrit dans un ADR, pas dans un comportement caché de prompt. Lors d'un diagnostic, enregistrer révision, environnement, périmètre, références et résultat réellement observé ; ne pas inventer de profil d'ingénierie.

Pour les exports kOA Doc Server : sélectionner les sources explicitement, préserver noms/versions/empreintes, minimiser données sensibles et rapports privés ; les vues dérivées ne sont pas des propriétaires de contrats. Référence source et état de preuve restent distincts. Kristal Framework s'applique seulement dans le périmètre adopté par le propriétaire.

## Support de réalisation

[Kit implémentation](../implementation/00_START_HERE.md) : utiliser BACKLOG et STATE, lire les contrats de la tâche, vérifier le checkout, implémenter et exécuter les tests, actualiser la preuve et le prochain ticket. Le schema JSON structure les objets, la politique, les gardes et les transactions restent des obligations codées. Les fakes local-sim sont le premier environnement ; les effets live ne sont jamais un objectif implicite de la qualification.
