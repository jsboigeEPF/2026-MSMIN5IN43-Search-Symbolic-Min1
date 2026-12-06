"""Estimations (heuristiques) du nombre de coups restants.

Toutes sont **admissibles** : elles ne surestiment jamais le vrai nombre de
coups restants. L'argument est donné dans chaque docstring et contrôlé
empiriquement par :func:`controler_admissibilite` (et par les tests).

Rappel : un coup = glisser UN véhicule d'autant de cases qu'on veut. Une
estimation qui compte des *cases* (distance de la voiture rouge à la sortie)
ne serait donc PAS admissible : un seul coup peut faire avancer de 4 cases.

Chaque estimation est construite par une *fabrique* ``f(puzzle, depart)`` qui
renvoie une fonction ``h(etat) -> int``. La base de motifs a besoin d'un
précalcul propre à la grille, d'où ce découpage.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from operator import itemgetter

from .jeu import MUR, Etat, LimiteDepassee, Puzzle, distances_au_but

INFINI = math.inf


# ------------------------------------------------------------------- h0

def fabrique_nulle(puzzle: Puzzle, depart: Etat):
    """h0 = 0 : A* se comporte alors comme une recherche en largeur."""
    return lambda etat: 0


# ------------------------------------------------------------------- h1

def _bloquants(puzzle: Puzzle, etat: Etat, g: bytearray | None = None) -> set[int] | None:
    """Indices des véhicules sur la ligne de sortie, devant la voiture rouge.
    ``None`` si un mur ou un véhicule horizontal bloque pour toujours."""
    n = puzzle.taille
    if g is None:
        g = puzzle.occupation(etat)
    base = puzzle.ligne_sortie * n
    bloquants = set()
    for col in range(etat[0] + puzzle.rouge.longueur, n):
        m = g[base + col]
        if m == MUR:
            return None
        if m:
            i = m - 1
            if puzzle.vehicules[i].horizontal:
                return None  # véhicule horizontal sur la ligne de sortie : impasse
            bloquants.add(i)
    return bloquants


def fabrique_bloquants(puzzle: Puzzle, depart: Etat):
    """h1 = 1 + nombre de véhicules entre la voiture rouge et la sortie.

    Admissible : la voiture rouge doit bouger au moins une fois (+1) et chaque
    véhicule bloquant, qui est un véhicule différent, doit bouger au moins une
    fois pour libérer la ligne.
    """
    def h(etat: Etat):
        if puzzle.est_but(etat):
            return 0
        b = _bloquants(puzzle, etat)
        return INFINI if b is None else 1 + len(b)
    return h


# ------------------------------------------------------------------- h2

def _obstacles_bloquant(puzzle: Puzzle, etat: Etat, g: bytearray, i: int):
    """Pour un véhicule vertical ``i`` qui coupe la ligne de sortie, renvoie la
    liste des directions possibles (haut, bas) avec, pour chacune, l'ensemble
    des véhicules qui gênent. Une direction impossible (bord ou mur) est omise.
    """
    n = puzzle.taille
    v = puzzle.vehicules[i]
    r, q, lg, col = puzzle.ligne_sortie, etat[i], v.longueur, v.fixe
    options = []
    # vers le haut : la case la plus basse doit finir en r - 1
    haut = r - lg
    if haut >= 0:
        options.append(range(haut, q))
    # vers le bas : la case la plus haute doit finir en r + 1
    if r + lg <= n - 1:
        options.append(range(q + lg, r + lg + 1))
    resultat = []
    for lignes in options:
        genants = set()
        for ligne in lignes:
            m = g[ligne * n + col]
            if m == MUR:
                genants = None
                break
            if m:
                genants.add(m - 1)
        if genants is not None:
            resultat.append(genants)
    return resultat


def fabrique_bloquants_plus(puzzle: Puzzle, depart: Etat):
    """h2 = h1 + nombre de véhicules *supplémentaires et différents* qu'il faut
    forcément déplacer pour dégager les bloquants.

    Pour chaque bloquant coincé dans toutes ses directions, on note
    l'ensemble R des véhicules qui le gênent. Il faudra déplacer au moins un
    véhicule de R. Piège : si deux bloquants sont gênés par le même véhicule,
    un seul coup peut les libérer tous les deux ; ajouter +1 par bloquant
    surestimerait. On ne compte donc que des ensembles R **deux à deux
    disjoints**, choisis gloutonnement : chacun exige un véhicule distinct.
    On ignore aussi un bloquant si R contient un autre bloquant (déjà compté).
    """
    def h(etat: Etat):
        if puzzle.est_but(etat):
            return 0
        g = puzzle.occupation(etat)
        bloquants = _bloquants(puzzle, etat, g)
        if bloquants is None:
            return INFINI
        exigences = []
        for i in bloquants:
            options = _obstacles_bloquant(puzzle, etat, g, i)
            if not options:
                return INFINI  # ne peut quitter la ligne dans aucune direction
            if any(not genants for genants in options):
                continue  # une direction est déjà libre
            r = set().union(*options)
            if r & bloquants:
                continue
            exigences.append(r)
        supplement, pris = 0, set()
        for r in sorted(exigences, key=len):
            if not r & pris:
                supplement += 1
                pris |= r
        return 1 + len(bloquants) + supplement
    return h


# ------------------------------------------------------------------- base de motifs

@dataclass
class InfosMotif:
    vehicules: list[str]  # lettres gardées dans le puzzle simplifié
    nb_positions: int     # taille de la table
    temps_precalcul: float


def choisir_motif(puzzle: Puzzle, depart: Etat, taille_motif: int) -> list[int]:
    """Choisit les véhicules du motif : la voiture rouge, les bloquants, ceux
    qui gênent les bloquants, puis les plus proches de la ligne de sortie."""
    g = puzzle.occupation(depart)
    choisis = [0]

    def ajouter(i):
        if i not in choisis and len(choisis) < taille_motif:
            choisis.append(i)

    bloquants = _bloquants(puzzle, depart, g) or set()
    for i in sorted(bloquants):
        ajouter(i)
    for i in sorted(bloquants):
        for genants in _obstacles_bloquant(puzzle, depart, g, i):
            for j in sorted(genants):
                ajouter(j)
    r = puzzle.ligne_sortie
    reste = sorted(range(1, len(puzzle.vehicules)),
                   key=lambda i: (0 if not puzzle.vehicules[i].horizontal else 1,
                                  abs(puzzle.vehicules[i].fixe - r)
                                  if puzzle.vehicules[i].horizontal else 0, i))
    for i in reste:
        ajouter(i)
    return choisis


def fabrique_base_de_motifs(puzzle: Puzzle, depart: Etat, taille_motif: int = 7,
                            limite: int = 400_000):
    """h3 = distance exacte dans un puzzle **simplifié** où l'on ne garde que
    quelques véhicules (le « motif »).

    Précalcul : on résout le puzzle simplifié pour toutes ses positions
    atteignables (BFS depuis les positions gagnantes) et on range les
    distances dans une table. Pendant la recherche, on projette la vraie
    position sur le motif et on lit la table.

    Admissible : retirer des véhicules ne fait que libérer de la place. Toute
    solution du vrai puzzle, privée des coups des véhicules retirés, est une
    solution du puzzle simplifié, avec au plus autant de coups.
    """
    t0 = time.perf_counter()
    taille_motif = min(taille_motif, len(puzzle.vehicules))
    while True:
        indices = choisir_motif(puzzle, depart, taille_motif)
        simplifie = puzzle.restreindre(indices)
        projeter = itemgetter(*indices) if len(indices) > 1 else (lambda e: (e[0],))
        try:
            table = distances_au_but(simplifie, projeter(depart), limite)
            break
        except LimiteDepassee:
            taille_motif -= 1  # motif trop gros : on le réduit

    def h(etat: Etat):
        return table.get(projeter(etat), INFINI if not table else 0)

    h.infos = InfosMotif([puzzle.vehicules[i].lettre for i in indices], len(table),
                         time.perf_counter() - t0)
    return h


# ------------------------------------------------------------------- registre

ESTIMATIONS = {
    "h0": ("nulle", fabrique_nulle),
    "h1": ("véhicules bloquants", fabrique_bloquants),
    "h2": ("bloquants + gêneurs distincts", fabrique_bloquants_plus),
    "pdb": ("base de motifs", fabrique_base_de_motifs),
}


def fabriquer(nom: str, puzzle: Puzzle, depart: Etat):
    """Renvoie ``(h, temps_de_precalcul)``."""
    if nom not in ESTIMATIONS:
        raise ValueError(f"estimation inconnue : {nom} (choix : {', '.join(ESTIMATIONS)})")
    t0 = time.perf_counter()
    h = ESTIMATIONS[nom][1](puzzle, depart)
    return h, time.perf_counter() - t0


# ------------------------------------------------------------------- contrôle

@dataclass
class BilanAdmissibilite:
    estimation: str
    nb_positions: int
    violations: int           # positions où h > vraie distance
    pire_exces: float         # max(h - h*) ; <= 0 si admissible
    ratio_moyen: float        # moyenne de h / h* (positions non gagnantes)
    part_exacte: float        # proportion de positions où h == h*
    exemple_violation: Etat | None = None

    @property
    def admissible(self) -> bool:
        return self.violations == 0


def controler_admissibilite(puzzle: Puzzle, depart: Etat, noms=("h1", "h2", "pdb"),
                            limite: int = 300_000, distances: dict | None = None):
    """Compare chaque estimation à la vraie distance sur TOUTES les positions
    atteignables depuis ``depart``. Renvoie ``(bilans, distances)``."""
    if distances is None:
        distances = distances_au_but(puzzle, depart, limite)
    bilans = []
    for nom in noms:
        h, _ = fabriquer(nom, puzzle, depart)
        violations, pire, somme_ratio, nb_ratio, exactes, exemple = 0, -INFINI, 0.0, 0, 0, None
        for etat, vraie in distances.items():
            estime = h(etat)
            pire = max(pire, estime - vraie)
            if estime > vraie:
                violations += 1
                exemple = exemple or etat
            if estime == vraie:
                exactes += 1
            if vraie > 0:
                somme_ratio += estime / vraie
                nb_ratio += 1
        bilans.append(BilanAdmissibilite(
            nom, len(distances), violations, pire,
            somme_ratio / nb_ratio if nb_ratio else 1.0,
            exactes / len(distances) if distances else 1.0, exemple))
    return bilans, distances
