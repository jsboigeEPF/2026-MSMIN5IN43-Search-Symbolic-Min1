# Le lot A, étape par étape

Ce document explique le travail de @nicodanq : d'où viennent les données Wikidata, comment le graphe est construit et comment on l'interroge. Les commandes sont dans [COMMANDES.md](COMMANDES.md).

## L'idée en une minute

Plusieurs sources parlent des mêmes films et ne sont pas toujours d'accord. *Oppenheimer* a gagné 7 Oscars. Wikipédia dit 7, Wikidata dit 4.

Un graphe classique ne peut contenir que le fait : « Oppenheimer a 4 Oscars ». Le nôtre contient **qui** le dit, **quand**, et **avec quelle confiance**. C'est ce que permet RDF-star : attacher des informations à un fait, et pas seulement à un objet.

```text
1. liste des films ─► 2. moisson Wikidata ─► 3. graphe ─► 4. requêtes
                       (+ 6. état passé)       ▲
                       Wikipédia, OMDb ────────┘
5. une commande lance tout         7. une démo tourne sans réseau
```

**Le vocabulaire :**
- **Affirmation :** une source dit qu'un film a telle valeur, à telle date.
- **Triplet :** un fait en trois morceaux, par exemple (Oppenheimer, nombre d'Oscars, 4).
- **Réifier un triplet :** en parler, sans dire qu'il est vrai. « Wikidata dit que… »
- **Asserter un triplet :** l'affirmer pour de bon dans le graphe.
- **Vue courante :** la version la plus récente de ce que dit chaque source.

---

## Étape 1 : choisir les films

**Fichier :** [`harvest/films.py`](src/provenance/harvest/films.py), qui écrit `data/sample/films.csv`.

**But :** la liste des films nommés à l'Oscar du meilleur film de 2001 à 2026, soit **201 films et 26 cérémonies**.

**Comment ça marche :**
1. On lit la page Wikipédia « Academy Award for Best Picture ».
2. Wikipédia donne l'identifiant Wikidata de chaque film.
3. La fiche Wikidata donne son identifiant IMDb, qui sert de clé commune aux trois sources.

**Choix à défendre :** la liste ne vient pas de Wikidata, car 15 de ces films n'y ont aucune mention de l'Oscar du meilleur film. On aurait écarté justement les films sur lesquels Wikidata est incomplet, et la comparaison des sources aurait été faussée.

**Sécurité :** la page annonce le nombre de films de chaque cérémonie. Si le programme n'en lit pas autant, il s'arrête. Ce contrôle a détecté une vraie erreur : le producteur du film lauréat était pris pour un film.

---

## Étape 2 : moissonner Wikidata

**Fichier :** [`harvest/wikidata.py`](src/provenance/harvest/wikidata.py).

**But :** transformer les fiches Wikidata en affirmations, au format commun du groupe. On en obtient **848** pour les 201 films.

```json
{"entity_id": "tt15398776", "property": "oscarsWon", "value": "4", "source": "wikidata",
 "as_of": "2026-12-06T17:57:47Z", "method": "structured_field", "source_revision": "2575800596"}
```

**Comment ça marche :**
1. `fetch` télécharge les fiches par paquets de 20 et les garde en cache. Une fiche en cache n'est jamais redemandée.
2. `parse` lit cinq propriétés : durée, année de sortie, nombre d'Oscars, réalisateurs, Oscar du meilleur film.
3. `harvest` assemble le tout et vérifie que chaque fiche porte bien le bon identifiant IMDb.

**Choix à défendre :**
- **L'API plutôt que le service SPARQL de Wikidata :** le 6 décembre, ce service n'acceptait plus qu'une requête par minute.
- **Compter les Oscars :** on compte les prix du film qui sont décernés par l'Académie des Oscars. Nous avons vérifié les 290 prix cités par nos films : les 21 qui sont des Oscars sont tous comptés.
- **La durée « préférée » :** quand Wikidata marque une durée comme préférée, on ne garde que celle-là. Cela concerne 3 films et reste à valider en groupe, car le contrat demande une affirmation par valeur.
- **La politesse :** une pause entre les requêtes, et on attend quand Wikimedia le demande.

---

## Étape 3 : construire le graphe

**Fichier :** [`build.py`](src/provenance/build.py).

**But :** transformer les affirmations des trois sources en un graphe RDF-star.

Chaque affirmation devient un nœud qui **parle** d'un triplet et porte sa provenance :

```turtle
ex:claim_wikidata_tt15398776_oscarsWon_4_20261206T175747Z
    rdf:reifies <<( imdb:tt15398776 ex:oscarsWon 4 )>> ;   # ce qui est dit
    prov:wasDerivedFrom ex:Wikidata ;                      # par qui
    prov:generatedAtTime "2026-12-06T17:57:47Z"^^xsd:dateTime ;   # quand
    ex:method "structured_field" ;                         # lu comment
    ex:confidence 0.9 ;                                    # avec quelle confiance
    ex:sourceRevision "2575800596" .                       # dans quelle version de la fiche
```

**Le point clé :** le triplet entre `<<( … )>>` n'est **pas asserté**. Le graphe dit « Wikidata affirme 4 », pas « c'est 4 ». On peut donc y mettre « 4 » et « 7 » sans que le graphe se contredise.

**Deux graphes :**
- `graphe.ttl` contient seulement ce que disent les sources.
- `graphe_final.ttl` ajoute les valeurs retenues par la règle de résolution (lot B), cette fois assertées.

**Sécurité :** si une valeur retenue n'est affirmée par aucune source, le programme s'arrête. Rien n'est asserté sans provenance.

---

## Étape 4 : interroger le graphe

**Dossier :** [`queries/`](src/provenance/queries/), une question par fichier `.rq`.

| Requête | Question |
|---|---|
| `qui_affirme` | Qui dit quoi, quand, avec quelle confiance ? |
| `mono_source` | Quels faits ne reposent que sur une seule source ? |
| `contradictions` | Où une propriété à valeur unique a-t-elle plusieurs valeurs ? |
| `changements` | Qu'est-ce qui a changé dans une source entre deux dates ? |

**Comment lire la requête `mono_source` :**
1. Une sous-requête cherche la date la plus récente (`MAX`) de chaque source : c'est la vue courante.
2. On garde les affirmations qui datent de ce moment-là.
3. On regroupe par fait et on compte les sources différentes. S'il n'y en a qu'une, le fait est mono-source.

**Choix à défendre :** la première version comparait chaque affirmation à toutes les autres (`FILTER NOT EXISTS`). Les réponses étaient les mêmes, mais il fallait 16,5 s au lieu de 0,03 s (mesure du lot B sur 3 244 affirmations). **La façon d'écrire la requête compte plus que la technologie.**

**Preuve :** le vérificateur du lot C calcule les mêmes réponses en Python, sans SPARQL. Les deux sont d'accord sur 40 jeux de données tirés au hasard et sur les vraies données.

---

## Étape 5 : tout lancer en une commande

**Fichier :** [`__main__.py`](src/provenance/__main__.py), lancé par `python -m provenance`.

**Comment ça marche :** il enchaîne moisson, graphe, résolution, graphe final, vérification et visualisation. Il appelle les mêmes programmes que ceux qu'on lance à la main.

**Choix à défendre :**
- **Une source en panne n'arrête pas tout.** On garde sa dernière moisson, ou on continue sans elle, et c'est rappelé à la fin.
- **Pas de page si le graphe est faux.** Si le vérificateur trouve une erreur, la visualisation n'est pas créée.
- **La clé OMDb ne s'affiche jamais.** Le texte d'une erreur réseau contient l'adresse complète, donc la clé : on n'affiche que le type de l'erreur.

---

## Étape 6 : remonter dans le temps

**Où :** l'option `--as-of` de [`harvest/wikidata.py`](src/provenance/harvest/wikidata.py), fonction `fetch_past`.

**But :** lire les fiches Wikidata telles qu'elles étaient le 1er janvier 2024, pour voir ce qui a changé depuis.

**Comment ça marche :** Wikidata garde toutes les versions de ses fiches. On demande la dernière version d'avant cette date, et l'affirmation porte la date de cette version.

**Choix à défendre :** seules les fiches des films sont anciennes. Les noms des réalisateurs et la liste des Oscars restent ceux d'aujourd'hui. Sinon, renommer une personne passerait pour un changement du film.

**Résultat : 33 changements**, 22 sur des durées et 11 sur des Oscars. Ces 11 ont deux causes très différentes :

| Cause | Films | Exemple |
|---|---|---|
| Le monde a changé | 5 | *Anora* : de 0 à 5 Oscars, gagnés en 2025 |
| La source a été complétée en retard | 6 | *Nomadland* : de 1 à 3 Oscars, pourtant gagnés en 2021 |

Comparer la date de l'affirmation à celle de la cérémonie permet de distinguer les deux.

---

## Étape 7 : la démo sans réseau

**Fichiers :** [`demo.py`](src/provenance/demo.py) et `data/sample/demo/`, lancés par `python -m provenance --demo`.

**But :** avoir un plan B le jour de la soutenance, si le réseau ou une API tombe.

**Comment ça marche :** les vraies affirmations de 16 films sont dans le dépôt. Chaque film a été choisi pour ce qu'il montre, et la raison est écrite dans `demo.py`. Les quatre requêtes y trouvent toutes des réponses.

**Preuve :** elle a été essayée dans une copie propre du projet, sans internet.

**Contenu :** les trois sources et l'état passé de Wikidata, soit 299 affirmations et 14 contradictions.

---

## Ce que les données nous ont appris

- **Sur les Oscars, Wikidata n'est jamais au-dessus de Wikipédia :** il donne le même nombre pour 166 films et un nombre plus petit pour 35. Wikidata est incomplet, pas contradictoire au hasard.
- **Avec deux sources seulement, la règle se trompe sur *Oppenheimer* :** elle croit Wikidata, jugé plus fiable, et retient 4. Avec OMDb, qui dit 7 comme Wikipédia, elle retient 7.
- **Les écarts de durée sont souvent d'une minute**, ou viennent des versions longues (*Le Seigneur des anneaux*).

## Les limites à connaître

- Une propriété entièrement supprimée par une source reste dans la vue courante : sans nouvelle affirmation, il n'y a pas de date plus récente.
- Deux écritures d'un même nom, comme « Dan Kwan » et « Daniel Kwan », comptent pour deux personnes.
- Une ancienne version d'une fiche a pu être lue juste après une erreur ou un vandalisme.
- L'historique ne porte que sur Wikidata, et sur une seule date passée.

## Questions probables en soutenance

**Pourquoi RDF-star et pas du RDF classique ?**
En RDF classique, un triplet n'a pas d'étiquette. Il faut le décomposer en plusieurs triplets (réification), ce qui donne 53 % de quads en plus sur nos données (mesure du lot B).

**Et les graphes nommés ?**
Ils sont plus compacts et plus rapides chez nous. Mais leurs informations portent sur un groupe de faits, pas sur chaque affirmation.

**Pourquoi ne pas asserter directement ce que disent les sources ?**
Parce que le graphe affirmerait à la fois 4 et 7. On sépare ce qui est dit de ce qu'on retient.

**D'où vient la confiance de 0,9 ?**
C'est la fiabilité de la source multipliée par la qualité de la lecture. Wikidata : 0,9 × 1,0 = 0,9. Wikipédia lu dans un tableau : 0,85 × 0,8 = 0,68. Les valeurs de départ sont des hypothèses du groupe.

**Comment savez-vous que vos requêtes sont justes ?**
Un autre membre a écrit un vérificateur sans SPARQL, à partir des mêmes définitions. Les deux donnent les mêmes réponses.

**Deux valeurs différentes, est-ce toujours une contradiction ?**
Non. Un film peut avoir deux réalisateurs. Seules la durée, l'année de sortie et le nombre d'Oscars doivent avoir une valeur unique.

**Que se passe-t-il si Wikidata est en panne ?**
Le pipeline garde sa dernière moisson et le signale. Et la démo n'a besoin d'aucun réseau.
