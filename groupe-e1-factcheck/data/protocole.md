# Protocole du lot C

Rédigé le 2026-12-04 par un agent (Claude Code), **avant** toute recherche de nouvelles affirmations et avant toute requête les concernant. L'ordre des commits Git montre seulement que ce texte précède la liste des candidates et leurs résultats ; il ne prouve rien de plus.

Biais connus : le même agent a écrit le pipeline et a vu le cache Wikidata des affirmations A1 à A10 et la liste des communes de plus de 150 000 habitants. D'où le critère d'exclusion E3.

## 1. Nombre visé

8 nouvelles affirmations (A11 à A18), 6 au minimum. Une case sans article éligible reste vide et le manque est signalé.

| Famille | Grandeur | Nombre |
|---|---|---|
| F1 | population d'une commune française, année écrite | 3 |
| F2 | population d'un département ou d'une région, année écrite | 1 |
| F3 | hauteur d'un édifice | 2 |
| F4 | fréquentation annuelle d'un musée ou d'un monument, année écrite | 1 |
| F5 | superficie, longueur ou altitude | 1 |

## 2. Critères

Inclusion (tous) :

- I1 : page d'un média (presse, radio, télévision, site d'information à rédaction identifiable) ;
- I2 : page réellement lue, publiée depuis le 2022-01-01, avec une date visible ;
- I3 : une phrase affirme un seul chiffre, avec un sujet identifiable et une grandeur de la famille ;
- I4 : pour F1, F2 et F4, l'année de la valeur figure dans la phrase ou dans la phrase voisine du même paragraphe (les deux sont alors citées) ;
- I5 : citation recopiée sans modification.

Exclusion (un seul suffit) :

- E1 : Wikipédia, site dérivé de Wikidata, site de statistiques généré automatiquement, forum, réseau social ;
- E2 : institution, collectivité, office de tourisme ou site commercial (ce ne sont pas des médias) ;
- E3 : sujet de A1 à A10 ou des cas de test, ou commune présente dans le classement en cache (plus de 150 000 habitants) ;
- E4 : borne, intervalle, variation, comparaison ou classement (« plus de », « entre », « a gagné ») ;
- E5 : conditionnel ou projection ;
- E6 : page illisible ou payante avant la phrase (elle n'est pas réessayée) ;
- E7 : sujet déjà retenu (une affirmation par sujet), ou média déjà retenu deux fois.

## 3. Recherches et ordre de sélection

Outil : recherche web générale (résultats limités aux États-Unis par l'outil, non reproductibles à l'identique). Pour chaque famille, les requêtes sont lancées dans l'ordre ; les résultats sont examinés dans l'ordre reçu ; le premier article éligible remplit la case. La requête suivante n'est lancée que si la case n'est pas remplie. Chaque page ouverte et rejetée est notée avec son motif ; les résultats écartés sur leur seul titre ou domaine sont regroupés par motif.

| Famille | Requêtes, dans l'ordre |
|---|---|
| F1 | « commune habitants recensement Insee 2022 actualité presse locale » ; « ville compte habitants en 2021 Insee article » ; « nouveaux chiffres population légale 2023 ville habitants journal » |
| F2 | « département compte habitants en 2022 Insee article » ; « région compte habitants au 1er janvier 2023 Insee presse » |
| F3 | « tour inaugurée mètres de haut article » ; « cathédrale flèche culmine mètres de haut actualité » ; « pylône pont gratte-ciel hauteur mètres reportage » |
| F4 | « musée visiteurs en 2024 fréquentation article » ; « château visiteurs en 2023 bilan fréquentation presse » |
| F5 | « lac superficie km2 article » ; « sommet altitude mètres reportage » ; « fleuve long de kilomètres article » |

Aucune consultation de Wikidata, de Wikipédia ni d'un point SPARQL pendant la sélection. Une affirmation retenue n'est plus retirée ensuite, quel que soit son verdict.

## 4. Règles de verdict, figées

Les règles actuelles de `verify.py` s'appliquent sans changement (rangs, année citée absente => invérifiable, périmètre, ancienneté, seuil d'infirmation `max(5 %, t)`).

La tolérance `t` vient de la précision écrite, calculée avant requête et inscrite dans la fiche de l'affirmation :

- demi-unité du dernier chiffre significatif écrit, divisée par la valeur annoncée (« 8,7 millions » : 50 000 / 8 700 000 = 0,575 %) ;
- les zéros finaux d'un entier sont tenus pour non significatifs (« 158 000 » : ± 500) ;
- plafond de `t` : 3 % ;
- avec « environ », « près de », « quelque », « presque » : `t` = 3 %.

Confirmé si l'écart relatif est au plus `t` ; infirmé au-delà de `max(5 %, t)` ; à nuancer entre les deux. A1 à A10 gardent leurs tolérances actuelles.

## 5. Requête multi-étapes et fédérée

### Ce que dit la documentation (pages lues le 2026-12-04, aucune requête envoyée)

- `http://rdf.insee.fr/sparql` figure dans la [liste des points autorisés en fédération](https://www.mediawiki.org/wiki/Wikidata_Query_Service/User_Manual/SPARQL_Federation_endpoints) de WDQS.
- La [page démographie de l'Insee RDF](https://rdf.insee.fr/demo/index.html) donne le schéma : `?commune igeo:codeCommune "33063"^^xsd:token ; idemo:population ?p . ?p idemo:date ?d ; idemo:populationMunicipale ?n .` avec `igeo:` = `http://rdf.insee.fr/def/geo#` et `idemo:` = `http://rdf.insee.fr/def/demo#`.
- La même page annonce les années 2010 à 2014, mais propose aussi des fichiers 2015 et 2016 : **la couverture réelle est inconnue**, et probablement trop ancienne pour des articles récents.
- La [page d'accueil](https://rdf.insee.fr/index.html) annonce la Licence Ouverte, une publication expérimentale, et que le site insee.fr fait foi en cas d'écart.
- [WDQS](https://www.mediawiki.org/wiki/Wikidata_Query_Service/User_Manual) : 60 s au plus par requête ; en cas de 429, respecter `Retry-After`.

### Conception (F1)

1. Wikidata : libellé exact => élément, code commune `P374`, déclarations `P1082` avec rang et date.
2. Conversion du code en `xsd:token` (`STRDT`).
3. `SERVICE <http://rdf.insee.fr/sparql>` : population municipale du même code, pour l'année citée.
4. Python : verdict Wikidata (règles de la section 4), puis **croisement calculé** : même règle appliquée à la valeur Insee, écart Wikidata/Insee, accord ou désaccord. Le verdict publié reste celui de Wikidata ; le croisement est affiché à côté, sans texte saisi à la main.

Si l'Insee RDF ne couvre pas l'année citée, le croisement SPARQL est noté « année non couverte ». La valeur officielle est alors lue par script dans un fichier téléchargé sur insee.fr (non commité ; URL, millésime et licence dans `data/README.md`), et présentée comme jointure de fichier, pas comme fédération. F2 utilise le même principe avec le code département ou région, après lecture du schéma géographique.

### Envois prévus (plafond total : 15, chaque tentative HTTP comptée)

| Étape | Service | Envois |
|---|---|---|
| S1 : couverture de l'Insee RDF (années disponibles), par fédération | WDQS | 1 |
| S2 : communes, requête fédérée groupée (A11 à A13, et Lyon pour A8) | WDQS | 1 |
| S3 : département ou région | WDQS | 1 |
| S4 : autres affirmations, par libellé exact, groupées | WDQS | 1 |
| H1, H2 : contenu de révisions choisies (Amazone, Nil) | API Wikidata | 2 |
| H3, H4 : révisions parentes | API Wikidata | 2 |
| H5, H6 : resserrement autour d'un changement de rang | API Wikidata | 2 |
| Total prévu | | 10 |
| Réserve (erreurs, correction d'une requête) | | 5 |

Client existant, `max_retries=0`, cache et journal par défaut. Les fichiers insee.fr ne sont pas comptés comme envois SPARQL.

## 6. Étude Nil / Amazone

Révisions de départ, prises dans `data/history.json` :

- Amazone : 334758809, 334759162, 339021443, 454044059, 962581756, 1710075806, 1712046864 ;
- Nil : 249850277, 724254494, 889067328, 1294886085, 1712045581, 2319274748, 2465974747, 2540314911.

Pour chacune et sa révision parente, on extrait seulement les déclarations `P2043` : valeur, rang, qualificatifs, références. Aucun nom de contributeur n'est demandé. Un changement de rang est daté s'il est observé entre une révision et sa parente ; sinon on donne l'intervalle, sans l'interpoler.

## 7. Évaluation

- T9 (`sans_entite`, verdict écrit en dur) sort du score et est présenté à part : le score porte sur 7 cas.
- Baseline à tolérances égales : même `t` que le pipeline, décision binaire (confirmé si écart au plus `t`, sinon infirmé), première valeur de meilleur rang, sans date ni périmètre.
- Écart Wikidata / Insee 2025 : pour la France et les communes interrogées, tableau valeur Wikidata datée 2025, valeur Insee publiée avec URL lue, écart ; « non disponible » si l'une manque. La cause n'est pas supposée.

Métriques, rapportées séparément pour A1-A10 et A11-A18 :

- répartition des verdicts ;
- couverture Wikidata (part des affirmations avec une valeur pour l'année citée) ;
- couverture officielle (SPARQL, fichier, aucune) ;
- accord entre verdict Wikidata et croisement officiel, et écart relatif des valeurs ;
- différences pipeline / baseline ;
- accord avec l'annotation d'un membre, seulement si la fiche est remplie avant lecture des résultats ;
- nombre d'envois réels.

## 8. Ordre des étapes

1. Commit de ce protocole.
2. Sélection selon les sections 2 et 3 ; commit des candidates et des rejets.
3. Annotation par un membre sur `data/annotation_vierge.csv`, avant les résultats.
4. Inscription des tolérances et des périmètres dans les fiches ; commit.
5. Requêtes S1 à S4, puis H1 à H6.
6. Verdicts, vérificateur indépendant, baseline, mesures, page et notebook.

Tout écart à ce protocole est ajouté ci-dessous, avec sa date et son motif ; le texte au-dessus n'est pas réécrit.

## Écarts au protocole

- 2026-12-04, pendant la sélection : les trois requêtes F1 lancées sans filtre ne renvoyaient presque que des pages officielles (exclues par E2). Les recherches ont été relancées, et les suivantes lancées, en excluant des domaines dans l'outil (wikipedia.org partout ; insee.fr, vie-publique.fr, data.gouv.fr, banquedesterritoires.fr pour F1 et F2).
- 2026-12-04 : après les trois requêtes F1, aucune case F1 n'était remplie. Deux requêtes sont ajoutées : « la commune compte désormais habitants Insee 2022 » puis « village habitants en 2023 journal local ». Les critères ne changent pas. Ce second tour a été décidé après avoir vu les premiers résultats.
- 2026-12-04 : **I3 a été assoupli après avoir vu des résultats.** Il est lu ainsi : une phrase rédigée donnant une seule valeur de la grandeur de la famille. Une date ou un rappel d'une autre valeur dans la même phrase ne l'exclut pas ; une ligne de liste « Population : N » n'est pas une phrase.
- 2026-12-04, après relecture : une phrase de l'entrée précédente affirmant que les requêtes ajoutées avaient été écrites avant leur lancement est retirée, car l'historique ne le prouve pas.
- 2026-12-04, après relecture : A15 rejetée (I1 : site tenu par une personne) et A17 rejetée (I3 : légende de photo) ; elles ne sont pas repêchées. La recherche reprend au résultat suivant pour F3 et F5, avec les mêmes critères. F1 n'a plus de requête : sa troisième case reste vide. A11 et A12 ne seront utilisées que si un membre vérifie les mentions légales du Journal Catalan.
- 2026-12-04, après relecture : conception précisée, avant toute requête sur les nouvelles affirmations. Chaîne `chain.py` : résolution d'entité (libellé exact, classe, département) écrite d'avance dans `resolution.json`, 0 ou plusieurs éléments => invérifiable ; puis déclarations ; puis croisement. Les identifiants de classes de `resolution.json` sont écrits de mémoire par l'agent et ne sont pas vérifiés sur Wikidata : une classe fausse donne « invérifiable ». Tolérances calculées par `tolerance.py`. Règles de verdict : `src/factcheck/verify.py` figé au commit `9c84836`. Une fédération n'est annoncée que si son résultat n'est pas vide, sinon « pas de fédération ». A1 à A10 gardent leurs tolérances ; A6 (classement, sans chiffre) n'est pas dans la chaîne.
- 2026-12-04, seconde relecture : A19 rejetée (I1 : pas de rédaction identifiable) ; la case F5 reste vide. A18 reçoit l'année 2023, car la valeur décrit un état de chantier.
- 2026-12-04, avant exécution : lanceur `factcheck.chain_run`. Six envois prévus (libellés des classes, résolution en deux lots, déclarations, années couvertes par l'Insee RDF pour une commune témoin, croisement fédéré), neuf au plus, aucun réessai.
- **Règle de publication** : les verdicts actuels d'A1 à A10 sont conservés (`results.json`) ; ceux de la chaîne sont publiés à côté (`chain_results.json`) et toute divergence est signalée. Une classe dont le libellé lu n'est pas un de ceux de `classes.json` donne « invérifiable par notre requête » : elle n'est pas corrigée en silence ; une correction serait notée ici, datée.
- **Croisement des départements** : absent, y compris pour A13. Le schéma départemental de l'Insee RDF n'a pas été vérifié.
- 2026-12-04, avant tout envoi de la chaîne : A11 et A12 écartées (I1 : aucune équipe de rédaction identifiée dans les pages « mentions légales » et « à propos » du Journal Catalan). Pas de nouvelle recherche : il reste 4 nouvelles affirmations (A13, A14, A16, A18), **sous le minimum de 6**. Aucune annotation ne sera faite : **aucune mesure d'accord avec un jugement humain n'est publiée**.
