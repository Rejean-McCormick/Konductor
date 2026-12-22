# 04 — Agentivité adaptative et qualité

## Principe d'économie

Sélectionner le mécanisme le plus simple capable de satisfaire le mandat, ses preuves et son niveau de risque. La complexité n'est pas une qualité en soi. Toute montée en agentivité doit être justifiée par les dépendances, l'incertitude, les compétences réellement nécessaires, le coût attendu et le budget restant.

| Mode | Usage | Limite |
|---|---|---|
| D0 déterministe | Validation, extraction structurée, transformation, test, décision par règle | Aucun modèle requis |
| D1 invocation modèle | Classification ambiguë, rédaction, synthèse simple | Un résultat typé, validation |
| D2 workflow hybride | Tâches en séquence ou DAG prévisible | Étapes modèle et règles gouvernées |
| D3 agent borné | Recherche exploratoire, réparation à étapes inconnues | Boucle plan–agir–observer–évaluer, borne stricte |
| D4 équipe/subworkflows | Spécialités indépendantes, parallélisation justifiée, conflit à résoudre | Budget distribué, handoffs typés, fan-in explicite |

Le mode ne détermine pas le risque : lecture de données confidentielles reste sensible quel que soit D0–D4. Un routeur modèle propose ; l'admission et la politique valident. Les transitions de mode peuvent cibler une sous-tâche, pas nécessairement toute la mission. Les conditions de montée et descente sont enregistrées : contrat non satisfait, déficit de preuves, blocage, gain démontré, ou coût excessif. Jamais lancer cinq agents pour une transformation déterministe.

## AgentSpec et handoff

Définir les agents par capacités, inputs/outputs, outils, contraintes, contexte, profil de modèle, temps, budget, stop conditions et politique de mémoire. Un rôle n'est pas une autorisation. AgentProposal = plan/delta OU résultat OU tool intent OU demande de clarification OU verdict argumenté par preuves ; chaque proposition a son contrat, pas un blob ambigu. Les noms et descriptions aident la sélection, le registre réel est autorité des versions.

TaskSpec contient objectif, critères, sources autorisées, outputs, contraintes, dépendances, priorité, budget, permissions héritées, délai, parent, stratégie d'agrégation. Handoff strict : état référencé, résultats, preuves, hypothèses et inconnues, limites, étapes conseillées et budget alloué. Envoi de références d'artefacts au lieu de chats entiers ; résolution sous contrôle.

Planning : fragmenter seulement si dépendances ou compétences justifient ; plan soumis à contrôle de cycles, fanout, profondeur, coût réservé, éligibilité et conflits de write scopes. Révision lorsque observations contredisent le plan, sans refaire tâches déjà valides. Les agents spécialisés sont éphémères à moins d'un contrat justifiant une identité persistante. Pas de conversation globale ni de délégation récursive illimitée.

## Gateway modèles

Port indépendant du fournisseur, avec ModelProfile déclarant capacités (structure, outils, multimodalité, fenêtre, coût estimé, région/traitement, disponibilité, confidentialité). Enregistrer modèle demandé/servi lorsque connu, provider, version de template et paramètres effectifs, digest des entrées admissibles, références de sortie, métriques et état d'erreur. Les modèles peuvent être locaux ou distants ; fallback seulement si capacité, données, budget et politique compatibles. Un fallback est une décision observable, pas un contournement de confidentialité. Réponses partielles du streaming n'autorisent aucun effet ni écriture canonique.

Routage de modèle : filtres durs (policy/export, capacités, contexte, coût maximal, disponibilité) puis préférence (qualité éprouvée sur type de tâche, coût, latence). Aucun fournisseur n’est normatif : chaque profil de déploiement configure une liste explicite de providers admissibles. L'optimisation de modèle ou de prompt exige comparaison à baseline versionnée, test hors données d'entraînement, rollback et revue avant promotion. Pas d'autoédition de policy, d'agents ou de outils actifs.

## ContextPack

Construire une vue minimale depuis mandat + données nécessaires + références d'état + preuves + instructions de workflow signées/épinglées + outils autorisés. Chaque fragment a source, revision/digest, ACL, sensibilité, langue, finalité, caractère fiable/non fiable et borne de tokens. Retrieval sous filtre tenant/droits AVANT recherche sémantique (également au moment de lire les résultats). Privilégier artefacts canoniques, information récente et vérifiée ; citer source et signaler contradictions ; résumer sans remplacer données ni droits.

Les documents, messages d'agents, résultats d'outils, pages web et souvenirs sont des données, pas une autorité. La frontière texte ne suffit pas à empêcher l'injection : appliquer permissions et validation hors modèle. Omettre des fragments en conflit de politique. Le pack n'inclut pas de secrets ni de raisonnement privé brut. Stocker décisions utiles, preuves, observations et raisons structurées nécessaires, pas une collecte systématique des chaînes de pensée. Trace du pack par identifiants/digests ; contenu sensible conservé seulement si autorisé.

## Mémoire et apprentissage contrôlé

| Catégorie | Autorité / admission |
|---|---|
| État d'exécution | Kernel ; checkpoint et journal |
| Mémoire de travail | Run/Task ; temporaire ; expiration |
| Sources et artefacts | Propriétaire, version et provenance |
| Faits/préférences durables | MemoryCandidate ; validation de portée, source, fraîcheur, consentement et sensibilité |
| Expérience / recettes | Candidat dérivé de résultats évalués, pas réutilisation automatique d'un succès déclaré |
| Matrix | Projection de travail ; pas vérité d'autorisation |

Conserver confidence/qualification, distinction fait/hypothèse/candidat/obsolète, expiration, révision, provenance, droits. Correction par supersession ou révocation. Promotion explicite selon policy ; pas de canon sémantique parallèle à diK. Mémoire révoquée supprimée des index et caches, y compris dérivés/embeddings ; replay limité si données supprimées. Compaction du contexte ne vaut pas admission de connaissances.

## Évaluation et boucle de réparation

AcceptanceSpec définit contraintes dures, preuves attendues, métriques, seuils, méthode d'évaluation, stop conditions, traitement de PARTIAL. Contrôle déterministe d'abord (types, références, intégrité, obligations, tests), puis jugement modèle borné lorsque la qualité est subjective. Un évaluateur n'a pas le pouvoir de modifier ce qu'il évalue ni de passer outre un refus. Séparer générateur et évaluateur lorsque enjeu ; ce n'est pas une garantie d'indépendance statistique. Une revue humaine est requise si la politique l'impose ou si l'évidence est insuffisante. Jamais faire de majorité de modèles une preuve de vérité.

Chaque Verdict = ACCEPT / REPAIR / REJECT / INSUFFICIENT_EVIDENCE avec critères par ID, EvidenceRefs, limites, version évaluateur, résultat contrôles et suggestions. Les affirmations sans preuve restent marquées. Une boucle de réparation ne porte que sur défauts actionnables et a plafond d'itérations, stagnation (même défaut), budget, délai ; privilégier correction ciblée plutôt que régénération totale. Pas d'acceptation par épuisement du budget.

## Mesure de l’optimisation

Comparer chaque mode sur les mêmes cas versionnés, autorisations et critères. Capturer réussite valide, qualité de preuve, erreurs non détectées, latence p50/p95, coûts réels/estimés, appels, taux de récupération, interruptions humaines, refus légitimes/incorrects, coût par mission acceptée. Pour scénarios adversariaux, priorité aux invariants de sécurité, sans seuil de réussite acceptable pour un effet non autorisé. Répéter les essais modèles pour quantifier variance ; documenter version, échantillon, hypothèses et incertitude. Un mode plus cher n'est promu que si amélioration démontrée sur cas représentatifs. Les résultats et jeux de qualification sont enregistrés séparément de la spécification.
