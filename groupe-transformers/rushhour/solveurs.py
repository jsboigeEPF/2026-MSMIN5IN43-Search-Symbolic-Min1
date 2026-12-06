"""Solveurs : BFS, A*, IDA* et LDS.

Tous renvoient un :class:`Resultat` avec les mêmes compteurs, pour pouvoir les
comparer équitablement :

* ``noeuds_developpes`` : positions dont on a calculé les coups (« explorées ») ;
* ``noeuds_generes``    : positions produites comme voisines ;
* ``memoire_max``       : nombre maximal de positions gardées en mémoire ;
* ``temps``             : secondes de recherche (hors précalcul de l'estimation).

Avec ``journal=True``, chaque développement est enregistré (ordre, position,
g, h, f) : les tests s'en servent pour vérifier l'ordre de développement d'A*.

Un budget (``limite_noeuds``, ``limite_temps``) évite qu'une recherche ne
tourne indéfiniment : le résultat est alors marqué ``interrompu``.
"""

from __future__ import annotations

import heapq
import itertools
import math
import sys
import time
from collections import deque
from dataclasses import dataclass, field

from . import estimations
from .jeu import Coup, Etat, Puzzle

INFINI = math.inf
TAILLE_JOURNAL_MAX = 20_000


@dataclass
class Evenement:
    ordre: int
    etat: Etat
    g: int
    h: float
    f: float


@dataclass
class Resultat:
    algorithme: str
    estimation: str | None
    trouve: bool
    solution: list[Coup]
    noeuds_developpes: int
    noeuds_generes: int
    memoire_max: int
    temps: float
    temps_precalcul: float = 0.0
    interrompu: bool = False
    optimal_garanti: bool = False
    journal: list[Evenement] = field(default_factory=list)
    abandon: bool = False  # LDS a épuisé ses écarts : ne prouve PAS l'absence de solution

    @property
    def longueur(self) -> int | None:
        return len(self.solution) if self.trouve else None

    @property
    def statut(self) -> str:
        """« résolu », « temps dépassé », « abandon » ou « insoluble ».

        « insoluble » n'est renvoyé que par un algorithme complet (BFS, A*, IDA*)
        qui a fini son exploration sans trouver : c'est alors une preuve.
        """
        if self.trouve:
            return "résolu"
        if self.interrompu:
            return "temps dépassé"
        if self.abandon:
            return "abandon"
        return "insoluble"

    @property
    def nom(self) -> str:
        return self.algorithme + (f" + {self.estimation}" if self.estimation else "")


class _Budget:
    def __init__(self, limite_noeuds, limite_temps):
        self.limite_noeuds = limite_noeuds
        self.fin = time.perf_counter() + limite_temps if limite_temps else None

    def epuise(self, developpes: int) -> bool:
        if self.limite_noeuds is not None and developpes >= self.limite_noeuds:
            return True
        # on ne lit l'horloge que de temps en temps
        return (self.fin is not None and developpes % 256 == 0
                and time.perf_counter() > self.fin)


class _Interruption(Exception):
    pass


def _chemin(parents: dict, etat: Etat) -> list[Coup]:
    coups = []
    while parents[etat] is not None:
        etat, coup = parents[etat]
        coups.append(coup)
    coups.reverse()
    return coups


# ------------------------------------------------------------------- BFS

def bfs(puzzle: Puzzle, depart: Etat, limite_noeuds=None, limite_temps=None,
        journal=False) -> Resultat:
    """Recherche en largeur : essaie tous les coups niveau par niveau.
    Lente mais trouve toujours la solution la plus courte (référence)."""
    t0 = time.perf_counter()
    budget = _Budget(limite_noeuds, limite_temps)
    parents: dict = {depart: None}
    profondeur = {depart: 0}
    file = deque([depart])
    developpes = generes = 0
    evenements = []

    def resultat(trouve, solution, interrompu=False):
        return Resultat("BFS", None, trouve, solution, developpes, generes, len(parents),
                        time.perf_counter() - t0, interrompu=interrompu,
                        optimal_garanti=True, journal=evenements)

    if puzzle.est_but(depart):
        return resultat(True, [])
    while file:
        etat = file.popleft()
        if budget.epuise(developpes):
            return resultat(False, [], interrompu=True)
        developpes += 1
        g = profondeur[etat]
        if journal and len(evenements) < TAILLE_JOURNAL_MAX:
            evenements.append(Evenement(developpes, etat, g, 0, g))
        for coup, suivant in puzzle.voisins(etat):
            generes += 1
            if suivant not in parents:
                parents[suivant] = (etat, coup)
                profondeur[suivant] = g + 1
                if puzzle.est_but(suivant):
                    return resultat(True, _chemin(parents, suivant))
                file.append(suivant)
    return resultat(False, [])


# ------------------------------------------------------------------- A*

def astar(puzzle: Puzzle, depart: Etat, h, limite_noeuds=None,
          limite_temps=None, journal=False, nom_estimation="?") -> Resultat:
    """A* : développe toujours la position de plus petit f = g + h.

    Avec h admissible, la solution trouvée est optimale.

    Les positions déjà développées sont rouvertes si on les retrouve par un
    chemin plus court : c'est nécessaire quand h est admissible mais pas
    *consistante* (cas possible pour h2).
    """
    t0 = time.perf_counter()
    budget = _Budget(limite_noeuds, limite_temps)
    compteur = itertools.count()
    hd = h(depart)
    ouverts = [(hd, hd, next(compteur), 0, depart)]
    meilleur_g = {depart: 0}
    parents: dict = {depart: None}
    developpes = generes = 0
    evenements = []

    def resultat(trouve, solution, interrompu=False):
        return Resultat("A*", nom_estimation, trouve, solution, developpes, generes,
                        len(meilleur_g), time.perf_counter() - t0, interrompu=interrompu,
                        optimal_garanti=True, journal=evenements)

    if hd == INFINI:
        return resultat(False, [])
    while ouverts:
        f, hv, _, g, etat = heapq.heappop(ouverts)
        if g > meilleur_g[etat]:
            continue  # entrée périmée : on a trouvé mieux depuis
        if puzzle.est_but(etat):
            return resultat(True, _chemin(parents, etat))
        if budget.epuise(developpes):
            return resultat(False, [], interrompu=True)
        developpes += 1
        if journal and len(evenements) < TAILLE_JOURNAL_MAX:
            evenements.append(Evenement(developpes, etat, g, hv, g + hv))
        ng = g + 1
        for coup, suivant in puzzle.voisins(etat):
            generes += 1
            if ng < meilleur_g.get(suivant, INFINI):
                hs = h(suivant)
                if hs == INFINI:
                    continue  # impasse certaine
                meilleur_g[suivant] = ng
                parents[suivant] = (etat, coup)
                heapq.heappush(ouverts, (ng + hs, hs, next(compteur), ng, suivant))
    return resultat(False, [])


# ------------------------------------------------------------------- IDA*

def ida_star(puzzle: Puzzle, depart: Etat, h, table_max: int = 50_000,
             limite_noeuds=None, limite_temps=None, journal=False,
             nom_estimation="?") -> Resultat:
    """IDA* : recherche en profondeur limitée par un seuil sur f, relancée avec
    un seuil plus grand tant qu'on ne trouve rien. Mémoire : le chemin courant
    plus une petite table de transposition bornée à ``table_max`` positions
    (0 = IDA* pur). Optimal si h est admissible.

    Élagage sûr : on ne bouge jamais deux fois de suite le même véhicule (deux
    glissements consécutifs se fusionnent en un seul coup, ou s'annulent).
    """
    t0 = time.perf_counter()
    budget = _Budget(limite_noeuds, limite_temps)
    compteurs = {"dev": 0, "gen": 0, "mem": 0}
    evenements = []
    chemin: list[Coup] = []
    sys.setrecursionlimit(max(sys.getrecursionlimit(), 10_000))

    def chercher(etat, g, hv, seuil, dernier, table):
        f = g + hv
        if f > seuil:
            return f
        if puzzle.est_but(etat):
            return True
        if table is not None:
            deja = table.get(etat)
            if deja is not None and deja <= g:
                return INFINI  # déjà exploré cette itération avec un g au moins aussi bon
            if deja is not None or len(table) < table_max:
                table[etat] = g
        if budget.epuise(compteurs["dev"]):
            raise _Interruption
        compteurs["dev"] += 1
        compteurs["mem"] = max(compteurs["mem"], len(chemin) + (len(table) if table else 0))
        if journal and len(evenements) < TAILLE_JOURNAL_MAX:
            evenements.append(Evenement(compteurs["dev"], etat, g, hv, f))
        enfants = []
        for coup, suivant in puzzle.voisins(etat):
            if coup[0] == dernier:
                continue
            compteurs["gen"] += 1
            hs = h(suivant)
            if hs != INFINI:
                enfants.append((hs, coup, suivant))
        enfants.sort(key=lambda e: e[0])
        minimum = INFINI
        for hs, coup, suivant in enfants:
            chemin.append(coup)
            r = chercher(suivant, g + 1, hs, seuil, coup[0], table)
            if r is True:
                return True
            chemin.pop()
            minimum = min(minimum, r)
        return minimum

    def resultat(trouve, interrompu=False):
        return Resultat("IDA*", nom_estimation, trouve, list(chemin) if trouve else [],
                        compteurs["dev"], compteurs["gen"], compteurs["mem"],
                        time.perf_counter() - t0, interrompu=interrompu,
                        optimal_garanti=True, journal=evenements)

    hd = h(depart)
    seuil = hd
    try:
        while seuil != INFINI:
            table = {} if table_max else None
            r = chercher(depart, 0, hd, seuil, -1, table)
            if r is True:
                return resultat(True)
            seuil = r
    except _Interruption:
        return resultat(False, interrompu=True)
    return resultat(False)


# ------------------------------------------------------------------- LDS

def lds(puzzle: Puzzle, depart: Etat, h, ecarts_max: int = 8, profondeur_max: int = 120,
        limite_noeuds=None, limite_temps=None, journal=False, nom_estimation="?") -> Resultat:
    """LDS (Limited Discrepancy Search) : on suit le conseil de l'estimation
    (toujours le voisin de plus petit h) et on s'autorise au plus k « écarts »
    (choisir un autre voisin). On essaie k = 0, 1, 2, ... ``ecarts_max``.

    Renonce à l'optimalité : rend la première solution trouvée, souvent vite
    mais pas forcément la plus courte.
    """
    t0 = time.perf_counter()
    budget = _Budget(limite_noeuds, limite_temps)
    compteurs = {"dev": 0, "gen": 0, "mem": 0}
    evenements = []
    chemin: list[Coup] = []
    sys.setrecursionlimit(max(sys.getrecursionlimit(), 10_000))

    def sonder(etat, k, vus):
        if puzzle.est_but(etat):
            return True
        if len(chemin) >= profondeur_max:
            return False
        if vus.get(etat, -1) >= k:
            return False  # déjà sondé avec au moins autant d'écarts disponibles
        vus[etat] = k
        if budget.epuise(compteurs["dev"]):
            raise _Interruption
        compteurs["dev"] += 1
        compteurs["mem"] = max(compteurs["mem"], len(vus))
        enfants = []
        for coup, suivant in puzzle.voisins(etat):
            compteurs["gen"] += 1
            hs = h(suivant)
            if hs != INFINI:
                enfants.append((hs, coup, suivant))
        enfants.sort(key=lambda e: e[0])
        if journal and len(evenements) < TAILLE_JOURNAL_MAX:
            hv = h(etat)
            evenements.append(Evenement(compteurs["dev"], etat, len(chemin), hv, len(chemin) + hv))
        for rang, (_, coup, suivant) in enumerate(enfants):
            restant = k if rang == 0 else k - 1
            if restant < 0:
                break
            chemin.append(coup)
            if sonder(suivant, restant, vus):
                return True
            chemin.pop()
        return False

    def resultat(trouve, interrompu=False, abandon=False):
        return Resultat("LDS", nom_estimation, trouve, list(chemin) if trouve else [],
                        compteurs["dev"], compteurs["gen"], compteurs["mem"],
                        time.perf_counter() - t0, interrompu=interrompu,
                        optimal_garanti=False, journal=evenements, abandon=abandon)

    try:
        for k in range(ecarts_max + 1):
            if sonder(depart, k, {}):
                return resultat(True)
    except _Interruption:
        return resultat(False, interrompu=True)
    # LDS n'explore pas tout : ne pas trouver ne prouve pas que la grille est insoluble
    return resultat(False, abandon=True)


# ------------------------------------------------------------------- registre

ALGORITHMES = {
    "bfs": "BFS (largeur)",
    "astar": "A*",
    "idastar": "IDA*",
    "lds": "LDS",
}


def resoudre(puzzle: Puzzle, depart: Etat, algorithme: str = "astar",
             estimation: str | None = "h2", **options) -> Resultat:
    """Point d'entrée unique : ``resoudre(puzzle, depart, "astar", "pdb")``."""
    if algorithme == "bfs":
        return bfs(puzzle, depart, **options)
    if algorithme not in ALGORITHMES:
        raise ValueError(f"algorithme inconnu : {algorithme} (choix : {', '.join(ALGORITHMES)})")
    estimation = estimation or "h0"
    h, precalcul = estimations.fabriquer(estimation, puzzle, depart)
    options["nom_estimation"] = estimation
    if algorithme == "astar":
        r = astar(puzzle, depart, h, **options)
    elif algorithme == "idastar":
        r = ida_star(puzzle, depart, h, **options)
    else:
        r = lds(puzzle, depart, h, **options)
    r.temps_precalcul = precalcul
    return r
