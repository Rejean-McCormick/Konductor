# Fixtures documentaires

Données fictives non confidentielles, à importer dans les tests sous temp directory. Elles ne sont pas une preuve de runtime.

- [ABI_CASES.json](ABI_CASES.json) : cas positifs et négatifs validés structurellement contre le [schema ABI](../contracts/KONDUCTOR_ABI.schema.json) par JSON Schema Draft 2020-12 avec format-checker.
- [CANONICAL_VECTORS.json](CANONICAL_VECTORS.json) : 5 cas SHA256 JCS simples sur UTF-8, clés, bool/null/int. Compléter les vecteurs RFC 8785 en K003 ; les exemples fournis ne couvrent pas tous les encodages/nombres.
- [EFFECT_BINDING_VECTORS.json](EFFECT_BINDING_VECTORS.json) : deux effets à cible différente, digest différent et approbation non réutilisable.
- [pilot](pilot/) : 3 documents fictifs dont une note volontairement contradictoire.
- [TRANSITIONS.json](../contracts/TRANSITIONS.json) : transitions permises avec noms de gardes ; aucune garde n'est évaluée par un JSON seul.

Un cas expected_valid=true signifie forme admissible par schema, pas signature authentifiée, capacité autorisée ou preuve vérifiée. Tous les tests sémantiques Q01–Q40 sont à implémenter et exécuter. Les digests de certains exemples de refs sont synthétiques; ne pas traiter ces valeurs comme preuves.
