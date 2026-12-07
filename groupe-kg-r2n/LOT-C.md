# Le lot C, étape par étape

Ce document explique le travail de @nassimJaz : lire Wikipédia, vérifier le graphe et le montrer. Le vocabulaire (réifier, asserter, vue courante) est expliqué dans [LOT-A.md](LOT-A.md), les commandes dans [COMMANDES.md](COMMANDES.md).

## L'idée en une minute

Le lot C répond à trois questions :

| Question | Programme |
|---|---|
| Que dit Wikipédia ? | [`harvest/wikipedia.py`](src/provenance/harvest/wikipedia.py) |
| Le résultat du groupe est-il juste ? | [`verify.py`](src/provenance/verify.py) |
| Comment le montrer ? | [`viz.py`](src/provenance/viz.py) |

---

## Étape 1 : moissonner Wikipédia

**But :** obtenir les affirmations de Wikipédia en anglais. Il y en a **834** pour les 201 films dans les données mesurées par le README. La correction faite ensuite pour *Bohemian Rhapsody*, dont le réalisateur manquait, en ajoute une.

**Comment ça marche :** on télécharge le texte source des pages (le *wikitexte*), puis on le lit avec des expressions régulières.

| Page | Ce qu'on y lit |
|---|---|
| La page du film, dans l'encadré (*infobox*) | durée, année de sortie, réalisateurs |
| « List of Academy Award-winning films » | nombre d'Oscars |
| « Academy Award for Best Picture » | Oscar du meilleur film |

**Choix à défendre :**
- **Pas de faux zéro.** Un film qui a une page mais n'est pas dans la liste des films primés a 0 Oscar. Un film mal lu aurait donc 0 lui aussi. Le programme s'arrête si une ligne du tableau est illisible, ou si un lauréat du meilleur film n'est pas dans la liste. Ce contrôle a révélé que *Le Retour du roi* (11 Oscars) était écrit dans un autre format que les autres.
- **On compare les liens, pas les titres affichés.** Deux films peuvent s'appeler « Crash ». On tient aussi compte des redirections de Wikipédia.
- **Ne rien dire plutôt que deviner.** Un format inconnu dans l'encadré ne donne aucune valeur, et le film apparaît « sans valeur » dans le bilan.
- **La date est celle du téléchargement.** Elle est gardée dans le cache : relancer le programme ne crée pas de nouvelles affirmations.

---

## Étape 2 : vérifier le graphe

**But :** prouver que le graphe est juste **sans faire confiance au code qui l'a construit**.

**Pourquoi il est indépendant :** il n'utilise ni SPARQL, ni `build.py`, ni `resolve.py`, ni les requêtes. Un test le garantit. La règle `accu` a été réécrite à partir du texte du README, sans lire le code du lot B.

**Ce qu'il contrôle :**
1. **La structure :** chaque affirmation a un fait, une source déclarée, une date, une méthode et une confiance entre 0 et 1.
2. **La fidélité :** le graphe contient exactement les affirmations moissonnées, sans ajout, oubli ni modification.
3. **La résolution :** les valeurs retenues sont bien celles que donne la règle `accu`.
4. **Les faits assertés :** aucun dans le graphe des sources, et seulement les valeurs retenues dans le graphe final.

**Preuve qu'il sert à quelque chose :** il accepte notre graphe et refuse les graphes faussés exprès, avec la bonne erreur à chaque fois. À montrer en direct, après `python -m provenance --demo` :

```bash
python -m provenance.verify outputs/demo/graphe.ttl data/sample/demo/*.jsonl
sed 's/ex:confidence 0.9 /ex:confidence 0.5 /' outputs/demo/graphe.ttl > outputs/faux.ttl
python -m provenance.verify outputs/faux.ttl data/sample/demo/*.jsonl
```

La première vérification répond « OK », la seconde « ÉCHEC ».

**Sa limite :** il partage `claims.py` avec le reste du projet. Une erreur dans le calcul de la confiance lui échapperait.

---

## Étape 3 : montrer le graphe

**But :** voir d'un coup d'œil qui dit quoi sur un film.

**Comment lire la page :** le film est à gauche, ses valeurs au centre, les sources à droite.
- **Trait plein** entre le film et une valeur : le fait est *asserté*, c'est la valeur retenue.
- **Pointillés :** le fait est seulement *réifié*, une source le dit.
- **Rouge :** les sources se contredisent.
- **Au survol d'un lien :** la source, la date, la méthode et la confiance.

**Choix à défendre :**
- **Un film à la fois.** Afficher les 201 films ensemble donnerait un nuage de points illisible.
- **Un seul fichier HTML**, qui ne charge rien d'Internet : la page marche le jour de la soutenance, même sans réseau.

---

## Questions probables en soutenance

**Pourquoi un vérificateur, puisque vous avez déjà des tests ?**
Les tests portent sur de petits exemples connus. Le vérificateur contrôle le vrai résultat, sur toutes les affirmations, avec un code écrit séparément.

**Est-il vraiment indépendant ?**
Il l'est du graphe, des requêtes et de la résolution. Il partage le format des affirmations et le calcul de la confiance.

**Dit-il que les valeurs sont vraies ?**
Non. Il dit que le graphe correspond aux sources et que la règle est bien appliquée. Savoir si la règle a raison, c'est le rôle du jeu de référence, rempli par un agent (voir le [README](README.md#protocole)).

**Votre règle fait-elle mieux que le vote majoritaire ?**
Sur 158 contradictions, les deux font le même choix 150 fois. `accu` en tranche 7 de plus, là où le vote est à égalité, et la dernière est une égalité pour les deux. Le gain est donc d'au plus 7 cas sur 158. Six sont dans le jeu de référence, et `accu` a raison sur 2 : 89 % d'exactitude contre 88 %, un écart trop petit pour conclure.

**Pourquoi Wikipédia en anglais ?**
L'encadré des films y est plus régulier, et une seule page donne le nombre d'Oscars de tous les films.

**Que se passe-t-il si Wikipédia change sa mise en page ?**
Le programme s'arrête avec un message clair si un tableau n'est plus lisible, au lieu de produire des données fausses. Le pipeline garde alors la dernière moisson.

**Wikipédia et Wikidata sont-ils indépendants ?**
Pas complètement : ils partagent des contributeurs. C'est une limite, car la règle suppose des sources indépendantes.
