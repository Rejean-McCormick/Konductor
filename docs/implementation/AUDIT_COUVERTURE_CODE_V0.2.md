# Audit de couverture du code — Konductor 0.2.0.dev0

**Date : 21 décembre 2026.** Périmètre : snapshot V0.1 comparé au kit d'implémentation IA et à la référence v2.0. Inspection statique des sources, du backlog, des schémas et des points de composition ; compléments source dans V0.2 et sept essais synthétiques ciblés. Ce rapport n'est pas une certification Q01–Q40.

## Résultat de l'audit

L'architecture précédente était nettement plus complète que son code. Les types de nœuds DECISION, FANOUT, FANIN, APPROVAL, SUBWORKFLOW étaient déclarés mais renvoyaient une erreur « UNCONFIGURED_NODE_CAPABILITY ». L'agent AGENT empruntait le chemin ANALYZE. Les services de plan dynamique, de réparation, de rétention et de promotion n'étaient pas tous raccordés aux façades/runtime ; les modules d'intégration externes étaient des frontières de contrat, pas des implémentations live.

La V0.2 apporte :
- Exécution conditionnelle native (branche non choisie SUPERSEDED), partitions bornées et agrégation de résultats.
- Agent D3 avec propositions ABI validées, artefact de proposition, budget d'itérations, vérification et réparation bornée.
- Sous-runs locaux en lecture seule, lignage persistant et réservation des consommables dans le parent ; pas encore de sous-runs récursifs/effets/approbation enfant.
- Interruptions de revue humaine liées à une décision immuable ; elles n'accordent jamais d'autorisation d'effet Hands.
- Extension contrôlée du plan avant évaluation, validation des graphes, endpoints de plan et chargement de bundles.
- Réservations et contrôle de profil/mandat au gateway ; contrôle des résultats et des omissions, rapport de finalisation plus complet.
- Retry queue bornée, traitement d'expiration, prise en compte d'incertitude usage, refus d'un dépassement de budget comme succès.
- Gouvernance des artefacts avec journal de revue, endpoints de mémoire, révocation logique et refus de rejeu de sources révoquées.
- Restore vérifié en quarantaine (non activable), readiness, worker, primitives de broker de credentials, de routing cellule et de promotion de registre.
- Deuxième migration additive (001 conservée), DTO d'événement ABI et catalogue de schémas, console enrichie.

**Il serait trompeur de conclure que tout le code du système cible est présent.** L'état de chaque ticket ci-dessous distingue la présence d'une implémentation locale et ses écarts restants. Les tâches ne sont pas DONE.

## Matrice de couverture K001–K048

Légende : **SOURCE** = composant substantiel écrit pour le profil local, à vérifier/comparer aux critères d'acceptation ; **PARTIEL** = obligation de code encore incomplète, même si du code existe ; **BLOQUÉ** = contrats/profils propriétaires ou externes non disponibles ; **QUALIF** = qualification à réaliser. SOURCE ne signifie pas PASS.

| Ticket | Couverture | Source et constat / reste à réaliser |
|---|---|---|
| K001 | PARTIEL | `pyproject.toml`, configs, CI, ADR ; lock reproductible complet avec hashes et installation propre non établis. |
| K002 | SOURCE | `domain/models.py`, `ports/interfaces.py`, `bootstrap.py` ; vérifier dépendances et frontières, compléter interfaces spécialisées. |
| K003 | PARTIEL | `contracts/canonical.py`, ids, errors ; profil JCS borné entier, vectors RFC étendus et stratégie nombres/Unicode à qualifier. |
| K004 | PARTIEL | Schémas distribués, validation ClientCommand/AgentProposal/Verdict, projection RuntimeEvent ; tous les DTO internes ne sont pas encore alignés aux types ABI. |
| K005 | PARTIEL | `contracts/states.py`, guards dans kernel/hands ; plusieurs écritures SQL de tâches ne passent pas encore par un unique registre de gardes. |
| K006 | SOURCE | Profil local, clock fake, provider/tool/policy fake ; injection complète d'IDs et config versionnée à qualifier. |
| K007 | SOURCE | SQLite, migrations 001/002, transactions et FK ; test de migration V0.1 existante, rollback et concurrence à faire. |
| K008 | SOURCE | `kernel/journal.py`, commit et hash chain, checkpoint transactionnel ; cross-check indépendant et reprise après crash à faire. |
| K009 | SOURCE | `kernel/service.py` admission, dedup, mandat, pin sources et owner ; scénarios de collision et révision à qualifier. |
| K010 | PARTIEL | `workflow/registry.py`, validation et loader, 8 workflows locaux ; WorkflowSpec ABI complet, state schema, tous stop rules et extensions de capabilities manquent. |
| K011 | PARTIEL | Reducer déterministe SET/APPEND et writer d'une vague contrôlé ; registre de ChannelSpec typé, write scopes et single-writer sur toutes les vagues manquent. |
| K012 | SOURCE | DAG compilé, dépendances, propagation conditionnelle, bornes structurelles et plan initial. |
| K013 | PARTIEL | Budgets, réservations, settlement, child_budget, overrun ; exactitude de tous coûts, transferts hiérarchiques récursifs et restitution/concurrence à vérifier. |
| K014 | SOURCE | Leases, fencing, vagues, renew, worker ; contention/équité distribuée à qualifier. |
| K015 | SOURCE | Pending results, barrière, contrôles de producteurs ; scénarios d'échec reducer et commit concurrent à durcir. |
| K016 | SOURCE | Pause, revue liée à artefact réponse, reprise ciblée, expiry, Hands approval ; clarification générique et concurrence multi-interruptions à qualifier. |
| K017 | PARTIEL | Replay lecture seule hash chain, refus si source révoquée ; reconstruction par snapshots, pas encore rejeu indépendant des reducers versionnés. |
| K018 | PARTIEL | Fork simulation et lineage ; delta de fork, dérivation exacte des scopes/canaux/sources, migration d'ancien runtime non finalisés ; live interdit. |
| K019 | PARTIEL | Annulation generation fence, expiry, retry queue, ambiguïté sans retry aveugle ; propagation aux enfants et crash/cancel multiworker à compléter. |
| K020 | PARTIEL | Matrix, watermark et outbox relay ; relais branché sur worker et consumer durable avec déduplication doivent être intégrés et qualifiés. |
| K021 | PARTIEL | ToolRegistry, validation fake-export et mediation ; plugins/tool schemas génériques, context injection et typed output restent à compléter. |
| K022 | SOURCE | Approbation exacte, décision fraiche, local policy et gates ; révocations/concurrence et autorité externe à qualifier. |
| K023 | SOURCE | Intent/dispatch/receipt ledger, idempotency key et fake persistent export ; tests de crash entre dispatch/receipt reportés. |
| K024 | PARTIEL | Reconcile UNKNOWN, no replay ; compensation autorisée en nouvelle opération, preuves de compensation et adaptateurs réels manquent. |
| K025 | SOURCE | Artefacts immuables, preuve scoping/digest, revue de lifecycle journalisée ; validation indépendante d'observations et cycle complet à qualifier. |
| K026 | PARTIEL | Gateway protégé par lease/mandate/reservation, profils, fake, adaptateur compatible optionnel ; modèle réel non activé, fallback cross-provider et pricing/policy egress à finaliser. |
| K027 | SOURCE | Pack borné, identité/hash, provenance, sources non fiables, omissions ; classification et politiques de minimisation fine à qualifier. |
| K028 | PARTIEL | AgentSpec, AgentRegistry, Episode (D3), RESULT ABI, réparation ; AgentRegistry in-memory non autorité persistée, autres types de propositions non raccordés génériquement au kernel. |
| K029 | PARTIEL | ModeRouter et patterns ; routage sémantique, décisions D0–D4 comparées et justification de l'utilité des modes à terminer. |
| K030 | PARTIEL | Plan extension, FANOUT/FANIN, subruns read-only avec budget et lineage ; proposition PLAN_DELTA automatique, supersede planifié général, sous-runs récursifs, handoffs d'effets restent. |
| K031 | SOURCE | EvidenceEvaluator, vérification version/digest/excerpt, verdict ABI, critères inconnus bloquants ; critères métier personnalisés et soft judge restent. |
| K032 | PARTIEL | Agent repair borné, rapport proof-bearing ; réparation ciblée par nouvelle tâche versionnée au niveau workflow et politique de partial à compléter. |
| K033 | PARTIEL | Memory propose/review/search/revoke accessible via API, evidence vérifiée ; recettes d'expérience versionnées, index/embeddings, approbation de provenance sémantique manquent. |
| K034 | PARTIEL | Retention révocation logique et artefacts dérivés, replay bloqué ; purge physique/backup, redaction irréversible et traitement complet des descendants non implémentés. |
| K035 | SOURCE | API FastAPI locale, auth bearer, route schema/events ABI ; test HTTP complet, validation taille streaming, conformité exhaustive des DTOs à faire. |
| K036 | SOURCE | CLI, SDK, worker et commandes ops/plan/import ; retry SDK robuste, stream resume/dedup client et SDK généré à compléter. |
| K037 | SOURCE | Console, lineage, workflows, interruptions et effets ; navigation, accessibilité, locales, opérations de mémoire et plan avancées à enrichir/qualifier. |
| K038 | PARTIEL | Pilote local, 8 workflows, essais ciblés ; benchmark D0–D4 et scénarios crash/chaos/replay systématiques pas exécutés. |
| K039 | PARTIEL | Postgres adapter et migrations ; composition TEAM et concurrence SQL ciblée, files et isolation tenant réelles non qualifiées (verrou coarse). |
| K040 | PARTIEL | Container sandbox et credential broker à TTL, limites et scope ; broker/sandbox non raccordés aux Hands actifs, qualification réelle OS/credentials requise. |
| K041 | BLOQUÉ | Frontières IK, Orgo, Konfid et OwnerContract ; vrais contrats/version/pins, mappings et tests owner non fournis. |
| K042 | BLOQUÉ | Frontières diK/Spek ; contrat lexique et réalisation éditoriale requis, aucune invention de traduction. |
| K043 | BLOQUÉ | Frontières MCP/A2A désactivées ; protocole/profil épinglé, discovery autorisé, auth, transport et réconciliation complets manquent. |
| K044 | PARTIEL | OIDC, télémétrie, breaker, health/readiness ; auth partagée, dashboards/SLO, export safe non intégrés. |
| K045 | PARTIEL | Backup SQLite/blob et vérification, restore en quarantaine, version pin ; vraie restauration activable, cohérence sous écritures concurrentes, rapprochement des receipts et migration contrôlée non qualifiés. |
| K046 | PARTIEL | CellRouter et fair_turns (primitives) ; topologie enterprise, quotas et pools intégrés, isolation régionale, load/chaos absents. |
| K047 | PARTIEL | CI initiale, manifeste et ReleaseRegistry conditionné à verificateur propriétaire ; SBOM, lock hashes, signature, promotion/rollback opérationnels manquent. |
| K048 | QUALIF | Campagne intégrale Q01–Q40 et profils, preuves indépendantes, release : NOT_RUN. |

## Ordre recommandé après ce lot de construction

1. **Compléter avant qualification** : contrats WorkflowSpec/TaskSpec/RunMandate/ChannelSpec, gardes universelles, agent propositions PLAN_DELTA/ROUTE/TOOL_INTENT/CLARIFICATION, compensation, versionnement/replay par reducer, politique des budgets et annulation de sous-runs.
2. **Compléter le profil de production** : vraie composition TEAM, isolation, fédération OIDC, credentials, effets/outils réels sous mandat et vraie gateway IA opt-in ; profil cellule, locks/SBOM et DR. Obtenir séparément les contrats des propriétaires.
3. **Qualification massive** : exécuter les tests unitaires, intégration, API/UI, faults, sécurité et charge ; reproduire Q01–Q40 et corriger systématiquement. Ne pas qualifier un ticket au vu d'un fichier seul.
4. **Preuves et livraison** : états réels et révisions, pas de certification sans preuves. Aucune action live autorisée par ce rapport.

Voir [essais ciblés V0.2](../evidence/SMOKE_COMPLEMENT_V0.2.md), [état de réalisation](../statut/ETAT_REALISATION.md), [guide du runtime](11_RUNTIME_LOCAL.md) et STATE machine.
