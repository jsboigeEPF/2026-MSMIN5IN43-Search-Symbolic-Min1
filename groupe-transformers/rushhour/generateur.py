"""Générateur de grilles Rush Hour (données 100 % synthétiques).

Trois méthodes, de la plus simple à la plus efficace :

* ``marche`` : on part d'une grille gagnante et on joue des coups au hasard.
  Comme les coups sont réversibles, la grille obtenue est forcément
  résoluble. Inconvénient mesuré : on obtient surtout des grilles faciles,
  car une marche au hasard reste près de son point de départ.
* ``composante`` : on tire une disposition de véhicules, on calcule la
  distance exacte à la victoire de TOUTES les positions atteignables (BFS
  depuis les positions gagnantes), puis on choisit une position à la distance
  voulue. La difficulté est connue exactement, mais une disposition tirée au
  hasard dépasse rarement 15 coups.
* ``recherche locale`` : on améliore une disposition pas à pas (retirer,
  déplacer, ajouter un véhicule) tant que sa position la plus dure s'éloigne
  de la victoire. On atteint ainsi 25 à 40 coups en quelques secondes.

La difficulté d'une grille = nombre de coups de sa meilleure solution.
"""

from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass
from pathlib import Path

from .jeu import Etat, LimiteDepassee, Puzzle, Vehicule, distances_au_but

LETTRES = "BCDEFGHIJKLMNOPQRSTUVWXYZ"


@dataclass
class Instance:
    nom: str
    texte: str
    taille: int
    nb_vehicules: int
    longueur_optimale: int
    methode: str
    graine: int

    def charger(self) -> tuple[Puzzle, Etat]:
        return Puzzle.depuis_texte(self.texte)

    @property
    def niveau(self) -> str:
        return niveau(self.longueur_optimale)


def niveau(longueur: int) -> str:
    if longueur <= 8:
        return "facile"
    if longueur <= 16:
        return "moyen"
    if longueur <= 28:
        return "difficile"
    return "très difficile"


def disposition_aleatoire(rng: random.Random, taille: int = 6, nb_vehicules: int = 10,
                          proba_camion: float = 0.3, gagnante: bool = False) -> tuple[Puzzle, Etat]:
    """Place la voiture rouge puis des véhicules au hasard, sans chevauchement.
    Aucun véhicule horizontal n'est placé sur la ligne de sortie (il bloquerait
    la sortie pour toujours)."""
    r = (taille - 1) // 2
    occupees = set()
    col_rouge = taille - 2 if gagnante else rng.randrange(0, taille - 2)
    vehicules = [Vehicule("A", True, r, 2)]
    etat = [col_rouge]
    occupees |= {(r, col_rouge), (r, col_rouge + 1)}
    essais = 0
    while len(vehicules) < nb_vehicules and essais < 500:
        essais += 1
        lg = 3 if rng.random() < proba_camion else 2
        horizontal = rng.random() < 0.5
        fixe = rng.randrange(taille)
        if horizontal and fixe == r:
            continue
        pos = rng.randrange(taille - lg + 1)
        v = Vehicule(LETTRES[len(vehicules) - 1], horizontal, fixe, lg)
        cases = set(v.cases(pos))
        if cases & occupees:
            continue
        occupees |= cases
        vehicules.append(v)
        etat.append(pos)
    return Puzzle(taille, vehicules), tuple(etat)


def par_marche_aleatoire(rng: random.Random, taille=6, nb_vehicules=10, nb_coups=30):
    """Méthode simple : grille gagnante puis ``nb_coups`` coups au hasard."""
    for _ in range(50):
        puzzle, etat = disposition_aleatoire(rng, taille, nb_vehicules, gagnante=True)
        precedent = None
        coups = 0
        # Mesuré : une marche finit souvent sur une position déjà gagnante (la
        # voiture rouge, libre, revient vers la sortie). On prolonge alors la
        # marche en privilégiant les coups qui quittent la victoire.
        while coups < nb_coups or (puzzle.est_but(etat) and coups < nb_coups + 200):
            choix = [(c, s) for c, s in puzzle.voisins(etat) if s != precedent]
            if coups >= nb_coups:
                choix = [x for x in choix if not puzzle.est_but(x[1])] or choix
            if not choix:
                break
            precedent = etat
            _, etat = rng.choice(choix)
            coups += 1
        if not puzzle.est_but(etat):
            return puzzle, etat
        # sinon la voiture rouge est coincée contre la sortie : autre disposition
    return puzzle, etat


def par_composante(rng: random.Random, taille=6, nb_vehicules=10, cible: int | None = None,
                   limite: int = 200_000, essais: int = 200):
    """Méthode qui vise une difficulté : renvoie ``(puzzle, etat, longueur)``
    avec ``longueur == cible`` (ou la plus grande possible si ``cible`` est
    None). Renvoie None si aucune disposition ne convient après ``essais``."""
    for _ in range(essais):
        puzzle, depart = disposition_aleatoire(rng, taille, nb_vehicules)
        try:
            dist = distances_au_but(puzzle, depart, limite)
        except LimiteDepassee:
            continue
        if not dist:
            continue  # disposition insoluble
        dmax = max(dist.values())
        voulu = dmax if cible is None else cible
        if voulu > dmax:
            continue
        candidates = sorted(e for e, d in dist.items() if d == voulu)
        return puzzle, rng.choice(candidates), voulu
    return None


def _reconstruire(taille: int, places) -> tuple[Puzzle, Etat]:
    """``places`` : liste de (horizontal, fixe, longueur, position), la rouge en premier."""
    vehicules = [Vehicule("A" if k == 0 else LETTRES[k - 1], h, f, lg)
                 for k, (h, f, lg, _) in enumerate(places)]
    return Puzzle(taille, vehicules), tuple(pl[3] for pl in places)


def _muter(rng: random.Random, taille: int, places) -> list:
    """Petite modification d'une disposition : retirer, déplacer ou ajouter un véhicule."""
    places = list(places)
    r = places[0][1]
    tirage = rng.random()
    if len(places) > 2 and tirage < 0.6:
        places.pop(rng.randrange(1, len(places)))
        if tirage < 0.25:
            return places  # simple retrait
    occupees = {c for h, f, lg, p in places for c in Vehicule("?", h, f, lg).cases(p)}
    for _ in range(100):
        lg = 3 if rng.random() < 0.3 else 2
        h = rng.random() < 0.5
        f = rng.randrange(taille)
        if h and f == r:
            continue
        p = rng.randrange(taille - lg + 1)
        if not set(Vehicule("?", h, f, lg).cases(p)) & occupees:
            places.append((h, f, lg, p))
            break
    return places


def par_recherche_locale(rng: random.Random, taille: int = 6, iterations: int = 150,
                         limite: int = 150_000, nb_depart: int = 11):
    """Recherche locale (hill climbing) sur les *dispositions* de véhicules.

    Les dispositions tirées au hasard donnent presque toujours des grilles
    faciles (rarement plus de 15 coups en 6x6). On part donc d'une disposition
    aléatoire et on la modifie petit à petit (retirer / déplacer / ajouter un
    véhicule), en gardant la modification si la position la plus éloignée de
    la victoire ne se rapproche pas.

    Renvoie ``(puzzle, distances, historique_des_scores)`` : ``distances``
    couvre toute la composante, qui contient des positions de TOUTES les
    difficultés entre 0 et le maximum.
    """
    def evaluer(places):
        puzzle, etat = _reconstruire(taille, places)
        try:
            dist = distances_au_but(puzzle, etat, limite)
        except LimiteDepassee:
            return -1, None, None
        if not dist:
            return -1, None, None
        return max(dist.values()), puzzle, dist

    puzzle, etat = disposition_aleatoire(rng, taille, nb_depart)
    places = [(v.horizontal, v.fixe, v.longueur, p) for v, p in zip(puzzle.vehicules, etat)]
    score, meilleur, distances = evaluer(places)
    historique = [score]
    for _ in range(iterations):
        if distances:  # on repart de la position la plus difficile de la composante
            pire = max(distances, key=distances.get)
            places = [pl[:3] + (p,) for pl, p in zip(places, pire)]
        candidat = _muter(rng, taille, places)
        s, pz, d = evaluer(candidat)
        if s >= score:
            places, score, meilleur, distances = candidat, s, pz, d
        historique.append(score)
    return meilleur, distances, historique


CIBLES = {"facile": [3, 5, 7, 8], "moyen": [10, 12, 14, 16],
          "difficile": [18, 20, 23, 26, 28], "très difficile": [30, 33, 36, 40, 45, 50]}


def generer_jeu_de_donnees(nb_par_niveau: int = 6, tailles=(6,), graine: int = 2026,
                           avec_marches: int = 6, cibles: dict | None = None,
                           nb_composantes: int = 6, iterations: int = 150,
                           bavard: bool = False) -> list[Instance]:
    """Jeu d'instances varié.

    1. ``nb_composantes`` recherches locales produisent des composantes
       difficiles ; dans chacune, on prélève des positions à la distance voulue
       (une même composante fournit des grilles faciles comme très dures).
    2. ``avec_marches`` grilles par marche aléatoire, pour comparaison.
    """
    rng = random.Random(graine)
    instances: list[Instance] = []
    cibles = cibles or CIBLES
    for taille in tailles:
        nb_min, nb_max = (8, 13) if taille == 6 else (11, 17)
        composantes = []
        for k in range(nb_composantes):
            g = rng.randrange(10**9)
            puzzle, dist, hist = par_recherche_locale(random.Random(g), taille, iterations,
                                                      nb_depart=rng.randint(nb_min, nb_max))
            if dist:
                composantes.append((puzzle, dist, g))
                if bavard:
                    print(f"  {taille}x{taille} composante {k + 1}: {len(dist)} positions, "
                          f"la plus dure à {max(dist.values())} coups (départ {hist[0]})")
        for nom_niveau, liste in cibles.items():
            for k in range(nb_par_niveau):
                cible = liste[k % len(liste)]
                possibles = [c for c in composantes if max(c[1].values()) >= cible]
                if not possibles:
                    continue
                puzzle, dist, g = possibles[k % len(possibles)]
                etat = rng.choice(sorted(e for e, d in dist.items() if d == cible))
                instances.append(Instance(
                    f"{taille}x{taille}-{nom_niveau.replace(' ', '-')}-{k + 1:02d}",
                    puzzle.texte(etat), taille, len(puzzle.vehicules), cible,
                    "recherche locale", g))
        for k in range(avec_marches):
            g = rng.randrange(10**9)
            puzzle, etat = par_marche_aleatoire(random.Random(g), taille,
                                                rng.randint(nb_min, nb_max), nb_coups=60)
            dist = distances_au_but(puzzle, etat)
            instances.append(Instance(f"{taille}x{taille}-marche-{k + 1:02d}", puzzle.texte(etat),
                                      taille, len(puzzle.vehicules), dist[etat], "marche", g))
    instances.sort(key=lambda i: (i.taille, i.longueur_optimale, i.nom))
    return instances


def sauver(instances: list[Instance], chemin) -> None:
    Path(chemin).parent.mkdir(parents=True, exist_ok=True)
    Path(chemin).write_text(json.dumps([asdict(i) for i in instances], ensure_ascii=False,
                                       indent=1), encoding="utf-8")


def charger(chemin) -> list[Instance]:
    return [Instance(**d) for d in json.loads(Path(chemin).read_text(encoding="utf-8"))]


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description="Génère un jeu d'instances Rush Hour.")
    p.add_argument("--sortie", default="data/instances.json")
    p.add_argument("--par-niveau", type=int, default=6)
    p.add_argument("--tailles", type=int, nargs="+", default=[6])
    p.add_argument("--graine", type=int, default=2026)
    p.add_argument("--composantes", type=int, default=6, help="recherches locales par taille")
    p.add_argument("--iterations", type=int, default=150, help="itérations par recherche locale")
    a = p.parse_args()
    import sys

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    jeu = generer_jeu_de_donnees(a.par_niveau, tuple(a.tailles), a.graine,
                                 nb_composantes=a.composantes, iterations=a.iterations,
                                 bavard=True)
    sauver(jeu, a.sortie)
    for i in jeu:
        print(f"{i.nom:28s} {i.longueur_optimale:3d} coups  {i.texte}")
    print(f"{len(jeu)} instances écrites dans {a.sortie}")
