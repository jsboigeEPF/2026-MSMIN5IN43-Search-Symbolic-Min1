# Vérifier des affirmations chiffrées avec Wikidata

## Membres

- `@pierre-ingrachen`
- `@Martin18l`

## Sujet

- **Identifiant du catalogue :** E1, Data journalism sémantique.
- **Problématique :** jusqu'où peut-on confirmer ou infirmer une affirmation chiffrée de média avec Wikidata, quand les valeurs sont datées, partielles, absentes ou concurrentes ?
- **MVP :** dix affirmations réelles sourcées (A1 à A10, dont huit chiffrées issues de médias) vérifiées par SPARQL, un notebook rejouable sans réseau, une étude de contradiction (Nil et Amazone) et une page web locale pour vérifier une phrase.

## Architecture

```
phrase ──> parse.py (lecture ou refus) ──> recherche d'entité (API wbsearchentities)
                                             │ choix et correction par l'utilisateur
claims_*.json ──> queries.py / dates.py ──> client.py (cache, débit) ──> WDQS
                                             │
                            verify.py / dates.py (verdict, incertitudes)
                                             │
                 data/results.json ──> web/results.js ──> web/index.html
```

| Élément | Rôle |
|---|---|
| `src/factcheck/` | client SPARQL avec cache, requêtes, verdicts, analyse de phrase, serveur local, historique |
| `web/index.html` | page unique : saisie d'une phrase, affirmations étudiées, étude de cas |
| `notebooks/factcheck.ipynb` | rejoue l'étude à partir du cache |
| `evaluation/` | vérificateur indépendant, baseline, jeux de phrases, résultats |
| `data/` | affirmations, résultats et caches (voir `data/README.md`) |

Pour A1 à A10 et les cas de test, les identifiants Wikidata (QID) sont **saisis à la main** dans `data/claims_*.json` (ou l'entité est désignée par son libellé exact) ; des requêtes SPARQL ramènent les déclarations avec rang, date `P585` et partie `P518`, puis le filtrage et le verdict sont faits en Python. L'enchaînement en plusieurs étapes (recherche d'entité puis requête) ne concerne que la saisie libre. Aucune requête n'est fédérée.

### Verdicts

`confirme`, `nuance`, `infirme`, `inverifiable`, et `non_verifie` quand le service ou le cache manque. Les seuils sont des choix du groupe.

- Valeur : confirmée jusqu'à 0,5 % d'écart (ou tolérance propre à l'affirmation, 3 % si « environ »), infirmée au-delà de 5 %.
- Rang obsolète ignoré ; rang préféré prioritaire, sauf pour une année citée.
- Année citée sans valeur correspondante : invérifiable.
- **Sans année citée** : une valeur datée de plus de 3 ans avant la consultation ne peut pas infirmer ; le verdict devient invérifiable et la date est affichée. La règle vaut pour toute grandeur quand la valeur vient d'une série (au moins deux dates), et seulement pour la population, les visiteurs et l'effectif quand elle est isolée. « Confirmé » et « à nuancer » restent, avec un avertissement. Le délai de 3 ans vise à tolérer le décalage de publication des populations légales de l'Insee (justification non vérifiée sur une source) et ne s'applique qu'aux valeurs simples, pas aux comparaisons, densités et classements.
- **Exception, écart énorme** : à partir d'un facteur 2 (dans un sens ou l'autre), le verdict reste « infirmé ». Une évolution de quelques années explique rarement un doublement de population, contrairement à une erreur d'ordre de grandeur ou de périmètre. C'est un choix, faux pour certaines grandeurs (fréquentation en 2020-2021, effectif après une fusion). Il a été ajouté après relecture, en connaissant les cas de test : T3 (rapport d'environ 2,4) ne dépend plus du délai.
- **En 2027 (soutenance de janvier)** : l'âge se compte en années depuis la date de la réponse. Une requête faite en ligne en 2027, non présente en cache, sur une valeur datée de 2023 ne pourra plus infirmer un écart inférieur à un facteur 2. Les réponses en cache gardent leur date de 2026, donc les résultats publiés et la démo hors ligne ne changent pas.
- Dates : « inauguré » ou « ouvert » consulte `P1619` ; « construit », « fondé » ou « créé » consulte `P571`, sans repli de l'une sur l'autre.

### Phrases acceptées par la saisie libre

Une phrase n'est lue que si elle correspond **en entier** à un gabarit : sujet, verbe, valeur, unité et date facultative. Grandeurs : population, visiteurs (année obligatoire), effectif, superficie (km², m², hectares), hauteur, altitude, longueur (km, m, cm), ou une année (événement, début, fin, construction, inauguration, naissance, mort). Exemples : « La tour Eiffel mesure 330 m. », « En 2020, Lyon comptait 522 228 habitants. », « La tour Eiffel a été inaugurée en 1889. ».

**Les formulations hors gabarit sont refusées**, côté serveur, avec des exemples acceptés. Beaucoup de phrases correctes le sont donc aussi. Sont notamment refusés : le passé ou le futur sans année (« La tour Eiffel mesurait 312 m ») ; « mesure N m » sans « de haut » ni « d'altitude » quand le sujet n'est ni un sommet ni une construction reconnue (« L'Everest mesure 8 849 m ») ; les modalités et qualificatifs de périmètre connus (« peut-être », « hors banlieue », « le nord de »). Seule exception de périmètre : « dans son aire métropolitaine » après une population, signalé sur la carte ; en saisie libre ce périmètre n'est pas contrôlé, le verdict est donc toujours « invérifiable ». **Ce n'est pas une garantie** contre les fausses lectures : le sujet reste un texte libre filtré par des listes de mots admis et refusés, forcément incomplètes. La carte de résultat indique l'entité, la propriété, la valeur et l'année réellement vérifiées. Si la propriété, la valeur, l'année ou le caractère approximatif corrigés diffèrent de la lecture de la phrase, ou si le nom de l'entité désigne autre chose que le sujet (les noms de type comme « tour » ou « mont » ne comptent pas), la carte annonce que la phrase saisie n'est pas jugée. Quand un des deux noms contient seulement l'autre (« Corée » et « Corée du Nord »), le badge porte « sous réserve : entité à confirmer » ; deux homonymes de même libellé ne sont pas détectés.

## Installation

Python 3.12, depuis `groupe-e1-factcheck/` :

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Aucune clé d'API ni variable d'environnement n'est nécessaire.

## Utilisation

### Démarrer le site

Depuis `groupe-e1-factcheck/`, avec Python 3.12 installé. Au premier lancement, les scripts créent `.venv` et installent les dépendances (réseau nécessaire cette fois-là).

| Mode | macOS, Linux | Windows (invite de commandes) |
|---|---|---|
| Hors ligne (par défaut) | `./start.sh` | `start.bat` |
| En ligne (toute phrase conforme) | `./start.sh --online` | `start.bat --online` |
| Autre port, hors ligne | `./start.sh --port 8001` | `start.bat --port 8001` |
| Autre port, en ligne | `./start.sh --online --port 8001` | `start.bat --online --port 8001` |

Sous PowerShell, écrire `.\start.bat`. `start.bat` n'a pas été essayé sur Windows.

Sans les scripts, après l'installation ci-dessus (ajouter `--online` ou `--port 8001` au besoin) :

```bash
# macOS, Linux
PYTHONPATH=src .venv/bin/python -m factcheck.server
```

```powershell
# Windows, PowerShell
$env:PYTHONPATH="src"; .venv\Scripts\python.exe -m factcheck.server
```

Ouvrir ensuite <http://127.0.0.1:8000> (ou le port choisi). Arrêt : `Ctrl+C` dans le terminal.

- **Hors ligne**, seules les réponses déjà en cache sont disponibles : les phrases listées dans `data/README.md` sont rejouables. Une autre phrase affiche « Requête absente du cache ».
- **En ligne**, le site interroge Wikidata, une requête à la fois avec au moins 5 s d'écart. Ne pas lancer deux serveurs en ligne en même temps.
- `web/index.html` s'ouvre aussi directement dans un navigateur, sans serveur, pour consulter les affirmations étudiées (sans saisie libre).

### Autres commandes

```bash
# Recalculer les verdicts des affirmations (hors ligne)
PYTHONPATH=src .venv/bin/python -m factcheck.verify

# Rejouer le notebook (hors ligne)
.venv/bin/jupyter nbconvert --to notebook --execute --inplace notebooks/factcheck.ipynb
```

En ligne, le client envoie une requête à la fois, espacée d'au moins 5 s, et respecte `Retry-After`. Ne pas lancer deux processus en ligne en même temps.

## Tests

```bash
.venv/bin/pytest -q
.venv/bin/python evaluation/independent_check.py
.venv/bin/python evaluation/measure.py
PYTHONPATH=src .venv/bin/python -m factcheck.parser_eval   # nécessite l'historique Git
```

Aucun test n'appelle le réseau. Au 2026-12-04 : 244 tests réussis. Modes d'échec couverts : donnée absente, valeur aberrante, valeurs concurrentes, mauvaise unité, délai ou panne du service, limitation de débit, cache illisible, entrées malformées, corps de requête incomplet.

## Résultats et évaluation

### Affirmations réelles (données consultées le 2026-12-04)

| Id | Affirmation | Verdict |
|---|---|---|
| A1 | Mont Blanc, 4 807,47 m en septembre 2026 | invérifiable |
| A2 | France, 69,1 millions d'habitants en 2026 | invérifiable |
| A3 | Louvre, 8,7 millions de visiteurs en 2024 | invérifiable |
| A4 | Inde, 1,429 milliard d'habitants mi-2023 | invérifiable |
| A5 | Jakarta, près de 42 millions d'habitants dans son aire métropolitaine | invérifiable |
| A6 | L'Amazone « semble » le plus long fleuve, « devançant de peu le Nil » | à nuancer |
| A7 | Burj Khalifa, 828 m | confirmé |
| A8 | Lyon, 522 228 habitants en 2020 | confirmé |
| A9 | Le viaduc de Millau dépasse la tour Eiffel de 19 m | infirmé |
| A10 | Mont Blanc, 4 805,59 m en septembre 2023 | confirmé |

Sources et citations : `data/claims_real.json`. La source d'A9 est un site touristique, pas un média, et A6 ne contient pas de chiffre (son verdict porte sur le seul rang : ni « de peu » ni « semble » ne sont testés) : les huit affirmations chiffrées de médias sont A1 à A5, A7, A8 et A10. A10 a été ajoutée en sachant que Wikidata contient cette mesure, pour la comparer à A1 : même montagne, le verdict dépend de la fraîcheur des données. Requêtes et incertitudes de chaque verdict : `data/results.json`, le notebook et la page web. Les cinq verdicts « invérifiable » viennent de l'absence, dans Wikidata, d'une valeur pour l'année visée.

Contradiction étudiée : la longueur de l'Amazone face à celle du Nil, avec l'historique des révisions et le contenu de révisions choisies (rangs, références ; `data/contradiction.md`).

### Vérificateur et baseline (`evaluation/results.md`)

- Le vérificateur, qui n'importe pas le pipeline, retrouve 20 verdicts sur 20.
- Sur 8 cas de test notés : pipeline 8/8, baseline (première valeur de meilleur rang) 6/8.
- 8 verdicts sur 20 diffèrent entre pipeline et baseline.

La règle « valeur ancienne » n'a changé aucun de ces 20 verdicts publiés. En saisie libre, elle peut changer le verdict d'une affirmation sans année quand la dernière valeur connue est ancienne et l'écart inférieur à un facteur 2.

### Analyseur de phrases (`evaluation/parser_results.md`)

Fausse lecture : phrase proposée à la vérification alors qu'un refus ou une autre lecture était attendu.

| Jeu | Avant (`b0e21d3`) | Liste de mots interdits (`1d7eb1f`) | Gabarits (actuel) |
|---|---|---|---|
| Mise au point (61 phrases) | 44/61 | 20/61 | 0/61 |
| Contrôle (30 phrases) | 14/30 | 5/30 | 0/30 |

Les phrases et les attentes ont été **rédigées par un agent (Claude Code), qui a aussi écrit les règles**. Les 0 actuels ne sont **pas une preuve de qualité** : les règles ont été ajustées sur ces phrases. Le jeu de contrôle a été écrit, selon l'agent, après les règles de `1d7eb1f`, mais l'historique Git ne le prouve pas : son 5/30 n'est pas établi comme une mesure sur des phrases non vues. Aucune mesure indépendante n'existe pour l'analyseur actuel. La version « liste de mots interdits » refusait aussi à tort 4 phrases de mise au point.

### Chaîne en plusieurs étapes (`data/chain_results.json`)

Exécutée une fois le 2026-12-04 (6 envois), après écriture du protocole (`data/protocole.md`) : contrôle des classes, résolution de l'entité par libellé et classe, puis déclarations de l'élément trouvé, puis croisement avec l'Insee.

```bash
PYTHONPATH=src .venv/bin/python -m factcheck.chain_run   # rejeu hors ligne depuis le cache
```

| Id | Chaîne | Remarque |
|---|---|---|
| A2, A4, A5 | invérifiable | pas de valeur pour l'année citée |
| A7, A8 | confirmé | comme le verdict publié |
| A9 | infirmé | comme le verdict publié |
| A1, A10 | invérifiable | « mont Blanc » désigne 8 montagnes : résolution non unique. **Divergence** pour A10, confirmé avec l'identifiant saisi à la main |
| A3 | invérifiable | aucun élément trouvé avec ce libellé et cette classe |
| A13 (Seine-et-Marne, 1 452 399 habitants en 2022) | confirmé | nouvelle |
| A14 (tour Pictet) | invérifiable | aucun élément trouvé |
| A16 (musées du Vatican, 2024), A18 (flèche de Notre-Dame, 2023) | invérifiable | pas de valeur pour l'année citée |

- **Pas de fédération** : le point d'accès `rdf.insee.fr` n'a rien renvoyé. La chaîne est multi-étapes, pas fédérée, et aucun croisement officiel calculé n'a abouti.
- Les résolutions ratées n'ont pas été retouchées après lecture des résultats.
- Nouvelles affirmations : 4 retenues (A13, A14, A16, A18), **sous le minimum de 6** fixé par le protocole. Sources : `data/candidates_lot_c.md`.
- Aucune annotation humaine : aucune mesure d'accord n'est publiée.
- Écart observé hors chaîne : pour la France au 1er janvier 2025, Wikidata donne 68 605 616 et [l'Insee](https://www.insee.fr/fr/statistiques/5225246) 68 852 000 (provisoire, relevé lors d'un audit par l'agent).
- Le cas de test T9 a son verdict écrit d'avance : sans lui, les scores sont de 7/7 (pipeline) et 5/7 (baseline). La baseline n'a pas été recalculée à tolérances égales.

## Limites et plan B

**Plan B sans réseau.** La page affiche les affirmations étudiées même ouverte directement (`web/index.html`). Le serveur hors ligne sait rejouer en saisie libre les phrases listées dans `data/README.md`, grâce à `data/demo_cache/`. Une autre phrase échoue avec un message explicite, sauf si elle est déjà dans le cache local.

**Limites.**

- La saisie libre repose sur des gabarits : elle refuse beaucoup de phrases correctes et peut encore accepter à tort un sujet qualifié. Relire la ligne « Vérifié » de la carte.
- L'entité est choisie par l'utilisateur ; une recherche peut proposer des homonymes.
- Seule la date `P585` est lue pour les quantités ; une valeur datée par une période est manquée.
- La date de référence de la règle d'ancienneté est celle de la réponse en cache, pas celle du jour.
- A1 à A10 n'ont pas de verdict de référence annoté à l'aveugle.
- Les huit cas de test notés et le vérificateur ont le même auteur que le pipeline, et l'historique Git ne prouve pas que les comportements attendus ont été écrits avant les requêtes.
- Les citations d'A1 à A10 ont été relevées puis recontrôlées le 2026-12-04 par un outil de lecture automatique : les dix figurent mot pour mot sur leur page. Aucune relecture humaine n'est consignée ; les citations du lot C n'ont pas été recontrôlées. A8 n'a pas de recoupement officiel : le lien Insee initial renvoyait une erreur 404 et les pages essayées à sa place n'ont pas pu être lues.
- Les valeurs de Wikidata peuvent avoir changé depuis la consultation.
- Le serveur est prévu pour un usage local uniquement.

**Dépendances externes et coût :** Wikidata Query Service et API de wikidata.org, gratuits, soumis à des limites de débit.

## Répartition du travail

D'après l'historique Git, tous les commits du dossier sont de `@pierre-ingrachen`, qui a dirigé le travail avec Claude Code : cadrage, choix des affirmations et des règles, lancement des étapes, arbitrages, slides. L'historique ne contient pas de contribution de `@Martin18l`.

## Slides de soutenance

`slides/soutenance-e1.pdf` (préparées avec Claude Code).

## Licences et références

- Code : MIT (licence du dépôt).
- Données Wikidata : [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
- Citations de médias : courts extraits avec lien et date, propriété de leurs éditeurs.
- Dépendances : versions figées dans `requirements.txt`, chacune sous sa propre licence.

Références :

- [Wikidata Query Service](https://query.wikidata.org)
- Erxleben et al., *Introducing Wikidata to the Linked Data Web*, ISWC 2014.
- Notebooks CoursIA, série SemanticWeb : `SW-4b-Python-SPARQL.ipynb` et `SW-5b-Python-LinkedData.ipynb`.

## Usage d'un agent de code

Une partie du code, des tests et de la documentation de ce projet a été produite avec l'aide de Claude Code (Anthropic), sous la direction du groupe.

### Déroulement

1. Un fichier de contexte (sujet, règles du dépôt, contraintes de débit) a été donné à l'agent.
2. Avant de coder : des affirmations de test et un plan en étapes, puis un développement étape par étape avec validation des choix.
3. La plateforme a ensuite été soumise à un **agent auditeur** (lecture seule), puis corrigée par un **agent développeur**, en trois tours de relecture et de correction.

### Ce que l'audit a trouvé

La saisie libre rendait des verdicts faux avec assurance : « La tour Eiffel ne mesure pas 330 m » était confirmé, « au moins 300 m » était infirmé, « 68.6 millions » était lu 68. Une liste de mots interdits ne suffisant pas, l'analyseur n'accepte plus que des phrases conformes en entier à un gabarit.

### Précautions et limites de cette méthode

- Les mêmes outils ont écrit le code, le vérificateur et les phrases d'évaluation : leur accord ne prouve pas la justesse.
- L'auditeur n'a pas pu exécuter les tests ni la démo (permissions refusées) ; ses derniers avis portent sur l'analyse des phrases et la lecture du code.
- Les citations ont été relevées et recontrôlées par un outil de lecture automatique.
- Un essai d'interface avec Angular a été abandonné au profit d'une page HTML simple.
