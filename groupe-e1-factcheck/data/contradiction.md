# Étude de cas : quel est le plus long fleuve, le Nil ou l'Amazone ?

Données consultées le 2026-12-04 (Wikidata, CC0). Propriété longueur : P2043.

## État actuel : la réponse dépend de la déclaration choisie

| Élément | Valeur (km) | Rang |
|---|---|---|
| Nil (Q3392) | 6 650 | préféré |
| Amazone (Q3783) | 6 400 | préféré |
| Amazone | 6 436 | normal |
| Amazone | 6 800 | normal |
| Amazone | 6 992,15 | normal |

Avec les rangs préférés, le Nil est plus long (6 650 > 6 400). Avec les valeurs 6 800 ou 6 992 km, présentes sur le même élément, l'Amazone l'est.
Une requête `wdt:` ne renvoie que le rang préféré et masque ce désaccord.
(Seules les déclarations non obsolètes de plus de 5 000 km ont été interrogées.)

## Historique (résumés de modification, `data/history.json`)

Amazone : 989 révisions lues, 30 citent P2043. Nil : 1 091 révisions lues, 17 citent P2043.

| Date | Élément | Événement | Révision |
|---|---|---|---|
| 2015-09-09 | Nil | création de 6 853 km | 249849213 |
| 2015-10-21 | Amazone | création de 6 992 km | 260686539 |
| 2016-05-10 | Amazone | modification vers 6 400 km, puis recréation de 6 992 km | 334758809, 334758964 |
| 2016-05-20 | Amazone | 6 800 km apparaît | 338861872 |
| 2016-05-21 | Amazone | 6 436 km créé | 339020228 |
| 2018-08-11 | Nil | suppression de 6 853 km | 724254494 |
| 2019-03-20 | Nil | 6 690 km apparaît | 889067328 |
| 2022-07-18 | Nil | création de 6 650 km | 1681383524 |
| 2026-09-05 | Nil | suppression d'une déclaration de 6 650 km (une autre subsiste) | 2540314911 |

Une révision se consulte à `https://www.wikidata.org/w/index.php?oldid=<révision>`.

## Contenu des révisions (rangs, références)

34 révisions (choisies, puis parentes) lues le 2026-12-04 par l'API de wikidata.org, en 6 envois, sans nom de contributeur ni résumé ; seules les déclarations `P2043` sont gardées dans `data/cache/`. Relecture hors ligne : `PYTHONPATH=src python -m factcheck.revisions`.

### Rangs

| Date | Élément | Observation | Révision (comparée à sa parente) |
|---|---|---|---|
| 2019-06-14 | Amazone, 6 400 km | passe de `normal` à `preferred` | 962581756 (parente 948559160) |
| 2022-07-18 | Nil, 6 650 km | déclaration créée directement au rang `preferred` | 1681383524 (parente 1679914666) |

Aucun autre changement de rang n'apparaît entre les états lus. Du 2016-05-21 au 2019-06-14, les quatre longueurs de l'Amazone sont au rang `normal` dans les états lus : le rang ne désignait alors aucune d'elles.

### Valeurs et déclarations

| Date | Élément | Changement observé entre une révision et sa parente | Révision |
|---|---|---|---|
| 2016-05-10 | Amazone | la déclaration portant la référence britannica.com passe de 6 992 à 6 400 km, la référence restant en place | 334758809 |
| 2018-08-11 | Nil | suppression d'un doublon de 6 853 km sans référence | 724254494 |
| 2019-03-20 | Nil | la déclaration « importée » passe de 6 853 à 6 690 km, référence inchangée | 889067328 |
| 2020-10-20 | Nil | suppression de la seule déclaration (6 690 km) | 1294886085 |
| 2025-03-03 | Nil | la déclaration « importée » passe de 6 690 à 6 650 km, référence inchangée | 2319274748 |
| 2026-02-23 | Nil | ajout d'une référence (`P248` Q455) à la déclaration préférée de 6 650 km | 2465974747 |
| 2026-09-05 | Nil | suppression de la déclaration « importée » | 2540314911 |

La suppression du 2020-10-20 laisse l'élément sans longueur à cette révision ; la même déclaration réapparaît dans les états suivants (vue le 2022-07-17), à une date non établie.

### Références du dernier état lu

| Élément | Longueur (km) | Rang | Référence |
|---|---|---|---|
| Amazone | 6 400 | préféré | britannica.com (consultée en 2015) |
| Amazone | 6 436 | normal | cia.gov, World Factbook |
| Amazone | 6 800 | normal | news.nationalgeographic.com, 2007 |
| Amazone | 6 992,15 | normal | deux publications de l'INPE (inpe.br), 2008 |
| Nil | 6 650 | préféré | `P248` Q455, sans adresse |

Pour l'Amazone, le dernier état lu date du 2022-08-24 ; les valeurs actuelles viennent de la requête en cache. Les libellés des éléments cités (Q455, et les parties `P518` Q285451 et Q58778 ajoutées en 2022) n'ont pas été lus.

## Interprétation et limites

- Wikidata conserve des valeurs concurrentes depuis au moins 2016 : c'est un désaccord entre déclarations, pas une erreur isolée.
- La longueur « du Nil » a elle-même changé de valeur (6 853, 6 690, 6 650 km).
- Sur le Nil, une valeur a été modifiée deux fois sans que sa référence change : la référence ne garantit pas la valeur affichée.
- Les rangs préférés actuels désignent la valeur référencée par britannica.com pour l'Amazone ; la raison de ce choix n'est écrite nulle part dans ce qui a été lu.
- Seules des révisions choisies ont été lues : un changement temporaire entre deux d'elles peut échapper.
- Aucune guerre d'édition n'est établie : les annulations comptées portent sur l'élément entier.
