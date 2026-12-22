# 08 — Sources, provenance et limites

## Sources internes

- znapshot_Konductor_12211050.zip : SNAPSHOT_INDEX.txt, README.md, AGENTS.md, docs/Konductor_Initial_Technical_Design.md, docs/ai/{INDEX,AI_CONTEXT}.md, docs/MULTILINGUE_ARCHITECTURE.md, docs/CODE_A_METTRE_A_JOUR_MULTILINGUE.md ; références AG2, CrewAI, LangGraph, MetaGPT, Microsoft Agent, Nexussy, SwarmCraft. Le rapport initial et ses références fournies restent inchangés ; leurs citations de recherche historiques ne sont pas traitées comme des liens actuels vérifiés.
- kOA_IA_TOTAL_STRUCTURE_20261221_141525_9a9fa882(4).zip :
  - projets/koa-digital-ecosystem-github-audit-075aead2/documents/docs/engineering/c0-2026-12-18-v1.1/Rejean-McCormick--Konductor/ENGINEERING_PROFILE.md : measurement RepoSurveyor 1.1.0, 18 fichiers actifs, 15 documentation, 6 804 lignes documentaires non vides, 0 application, 0 test ; exclusions et périmètre à conserver.
  - projets/koa-digital-ecosystem-github-audit-075aead2/documents/docs/engineering/c0-2026-12-18/Rejean-McCormick--Konductor/ENGINEERING_PROFILE.md : profil précédant la mesure 1.1.0, confirme absence source/test.
  - projets/koa-digital-ecosystem-3f25a9af/documents/docs/2-Technical-Reference/40-integration/multilingual/{RESPONSABILITES_DEPOTS_DIK_V6,CODE_A_METTRE_A_JOUR_MULTILINGUE}.md : frontière Konductor et partenaires.
  - README.md sous documents/ des projets interaction-kernel-0006e817, orgo-f3c6e92d, konfid-c41b6cd4, dik-d8e8ff24, spek-907a856d, katalyse-a98a1737 : responsabilités telles que décrites dans cet export.
  - projets/koa-digital-ecosystem-3f25a9af/documents/docs/integration/2026-11-09-branch-consolidation.md : branche 05 non incluse par cette livraison historique ; aucune intégration Konductor présumée.

## Vérifications complémentaires ciblées — 21 décembre 2026

Les références primaires suivantes étayent les décisions de conception, non une intégration ni une étude exhaustive de chaque framework. Les choix Konductor sont spécifiés dans le registre normatif.

| Source | Apport retenu |
|---|---|
| [LangGraph — Persistence](https://docs.langchain.com/oss/python/langgraph/persistence) et [Overview](https://docs.langchain.com/oss/python/langgraph/overview) | Séparation état thread et mémoire inter-thread, workflows déterministes et agentiques, checkpoint et reprise. |
| [Temporal — Event History](https://docs.temporal.io/encyclopedia/event-history) | Historique durable pour reconstruction, séparation commandes/événements. |
| [Temporal — Retry policies](https://docs.temporal.io/encyclopedia/retry-policies) | Placement d'appels non déterministes dans activités et retries ciblés ; nécessité de traiter idempotence. |
| [Anthropic — Building effective agents](https://www.anthropic.com/research/building-effective-agents) | Complexité graduée, orchestrateur/worker, évaluateur/optimiseur lorsque critères mesurables et bénéfice. |
| [OWASP — Excessive Agency](https://genai.owasp.org/llm2026/llm032026-excessive-agency/) | Permissions, fonctionnalités et autonomie minimales ; médiation par logique indépendante. |
| [OWASP — Prompt Injection](https://genai.owasp.org/llm2026/llm012026-prompt-injection/) | Menaces provenant d'outils, sources, pairs, mémoire ; ne pas compter sur une séparation de chaînes dans le prompt. |
| [MCP — Security Best Practices](https://modelcontextprotocol.io/docs/2025-11-25/tutorials/security/security_best_practices) | Audience des tokens, pas de passthrough, intégration sécurisée ; aucune version runtime adoptée. |
| [A2A — Core Concepts](https://a2a-protocol.org/latest/topics/key-concepts/) | Tâches, artifacts, discovery et authentification utiles à un adaptateur distant facultatif. |

## Limites de l'analyse

Pas de code source ou de runner de Konductor dans le snapshot, ni de tests exécutables. Aucun accès vérifié au dépôt actif, ni mesure réseau, benchmark comparatif, test de sécurité, qualification ou appel des services kOA. La référence v2.0 fixe le noyau propre à Konductor ; les garanties documentées font l'objet d'une qualification séparée. Les choix d'implémentation et intégrations réelles sont soumis aux profils et décisions propriétaires correspondants.
