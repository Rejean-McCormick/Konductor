# 11 — Console opérateur et expérience utilisateur

La console et les clients CLI/API sont des vues/contrôleurs du protocole. Ils ne lisent pas directement le store du runtime ni ne deviennent source d'autorisation. Toute action de contrôle suit la même commande typée, avec principal authentifié, précondition, confirmation et preuve.

## Navigation

| Surface | Affiche | Actions sous autorité |
|---|---|---|
| Mission | goal, critères, données, budget, locale, scopes, deadline | submit, clarifier, annuler |
| Runs | IDs, workflow/version, mode, status, progrès vérifiable, tenant visible | inspecter, filtrer |
| Workflow graph | nœuds, transitions, attempts, DAG courant, dépendances, barrière | inspecter, pause/resume selon scope |
| Timeline | événements commis dans l'ordre, stream watermark | filtrer, export autorisé |
| Approvals | cible, digest, effet, risque, portée, échéance, autorité, conséquence | approuver/rejeter si éligible |
| Effect ledger | intents, receipts, UNKNOWN, retry eligibility | réconcilier/escalader selon permissions |
| Artifacts | versions, lifecycle, provenance, EvidenceRefs, critère lié | lire, review, promouvoir, export distinct |
| Budget | réservé/consommé/estimation/usage inconnu, limite temporelle | demander modification mandat ; pas de dépassement implicite |
| Memory / context | refs de fragments et candidats admissibles, scope/omissions | review ou revoke si autorisé |
| Replay / fork | tree/lineage, checkpoint, digests, compatibilité, disponibilité | replay, fork simulation, fork live gated |
| Ops | quotas, queues, health, lag, incidents, DLQ | opérations selon rôle et procédure |

La vue run distingue état opérationnel (READY, RUNNING, WAITING, terminal), état des effets (intents ou UNKNOWN) et qualité (acceptance par critères). Un run CANCELLED ou FAILED peut conserver un effet à réconcilier. Un résultat partiel est affiché comme tel, jamais comme réussite visuelle. Le progrès est calculé sur tâches connues et critères obligatoires, pas sur un pourcentage artificiel. Les plans dynamiques peuvent évoluer.

## Parcours

### Créer une mission

L'opérateur sélectionne workflow/version ou capability admissible, renseigne objectif, données explicitement sélectionnées, locale et contraintes. L'interface prévisualise ce qui sera demandé et types de données pouvant être exportés. L'admission calcule le mandat effectif ; un écart avec la demande doit être visible. Elle n'expose pas d'option d'élévation de droits issue d'un modèle.

### Intervention humaine

Un interrupt cite son type, exigence, données nécessaires, délai et conséquence. L'approbation affiche l'effet exact, cible/paramètres et classes de données, impact, réversibilité, policy, expiry ; l'utilisateur confirme explicitement. Une modification matériellement significative invalide la décision, l'UI affiche « nouvelle approbation requise ». La décision n'est ni l'exécution ni un receipt de succès. Refus, expiration et indisponibilité ont des routes distinctes.

### Rejeu et expérimentation

Rejeu : sélectionner checkpoint/segment, vérifier disponibilité des données et versions, inspecter reconstruction sans modèle ni outil. Fork simulation est le défaut ; afficher branche parent et isolation, ressources autorisées. Fork live est une action séparée à risque, avec nouveau mandat et approbations. Aucun bouton ambigu « refaire » ne doit réexécuter des effets historiques.

### Annulation et récupération

La confirmation explique que l'annulation empêche les nouveaux travaux mais ne garantit pas undo. En présence d'effet externe en vol, afficher ledger et état de réconciliation. Une décision de compensation est un nouvel effet. L'utilisateur peut voir les limites de la continuité, pas de faux état « annulé sans impact » tant que le résultat est inconnu.

## Expérience et accessibilité

Interfaces localisables selon le contrat multilingue ; locale d'interface distincte de la locale des sources, du lexique et de la production. Statuts machine et IDs conservés. Accessibilité clavier, focus, erreurs près des champs, contrastes, sens d'écriture et lecteurs d'écran. Les tableaux donnent une vue structurée et export filtré. L'affichage de données sensibles exige ACL et redaction ; la fonctionnalité « afficher tout » ne contourne pas le scope. Ne jamais montrer chaîne de pensée privée ou secret, y compris dans l'inspection des agents. Les raisonnements de décision sont représentés par raisons synthétiques, preuves et règles appliquées.

## Qualification de l'interface

Les mêmes fixtures testent API/CLI/SDK/console : retry idempotent, curseur de stream, projection stale, état inconnu, erreur localisée sans changement de code, révision d'approbation et contrôle refusé, connexion expirée ou tenant voisin, affichage PARTIAL, fork par défaut simulé. Les vues ne simulent pas une réussite non confirmée par le runtime.
