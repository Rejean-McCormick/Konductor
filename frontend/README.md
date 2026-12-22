# Console opérateur

Première console intégrée, sans chaîne de compilation frontend : les sources HTML/CSS/JavaScript sont sous `src/konductor/web`, servies par FastAPI en loopback. Ce choix réduit la complexité du premier lot. Le contrat de service reste indépendant et une console React/TypeScript pourra remplacer cette façade lors de la qualification.

Lancer `konductor serve` après installation de l'extra HTTP. Utiliser exclusivement le jeton local affiché par le processus. Les états et actions sont reliés à l'API, et les fonctions réelles à risque restent désactivées.
