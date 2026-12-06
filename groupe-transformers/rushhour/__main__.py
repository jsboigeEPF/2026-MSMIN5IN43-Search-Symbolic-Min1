"""Résoudre une grille depuis le terminal.

    python -m rushhour "KK..E./...IE./CAAIE./CH.I../GHBJJF/G.BDDF" --algo astar --h pdb
    python -m rushhour --instance 6x6-difficile-01
"""

from __future__ import annotations

import argparse
import sys

from . import generateur
from .arbitre import verifier
from .estimations import ESTIMATIONS
from .jeu import Puzzle
from .solveurs import ALGORITHMES, resoudre


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Résout une grille Rush Hour.")
    p.add_argument("grille", nargs="?", help="grille texte (lignes séparées par /)")
    p.add_argument("--instance", help="nom d'une instance de data/instances.json")
    p.add_argument("--algo", default="astar", choices=list(ALGORITHMES))
    p.add_argument("--h", default="h2", choices=list(ESTIMATIONS))
    p.add_argument("--limite-temps", type=float, default=60)
    p.add_argument("--etapes", action="store_true", help="afficher chaque position")
    a = p.parse_args(argv)

    if a.instance:
        texte = next((i.texte for i in generateur.charger("data/instances.json")
                      if i.nom == a.instance), None)
        if texte is None:
            p.error(f"instance inconnue : {a.instance}")
    elif a.grille:
        texte = a.grille
    else:
        p.error("donnez une grille ou --instance")

    puzzle, depart = Puzzle.depuis_texte(texte)
    print(puzzle.afficher(depart), "\n")
    r = resoudre(puzzle, depart, a.algo, None if a.algo == "bfs" else a.h,
                 limite_temps=a.limite_temps)
    print(f"{r.nom} : {r.noeuds_developpes} positions explorées, mémoire {r.memoire_max}, "
          f"{r.temps:.3f} s (+ {r.temps_precalcul:.3f} s de précalcul)")
    if not r.trouve:
        print({"temps dépassé": "Échec : temps ou budget épuisé avant de trouver une solution.",
               "abandon": "Échec : LDS a épuisé ses écarts autorisés sans trouver "
                          "(cela ne prouve pas que la grille est insoluble).",
               "insoluble": "Cette grille n'a aucune solution (exploration complète)."}[r.statut])
        return 1
    print(f"Solution en {r.longueur} coups : " + " ".join(puzzle.decrire_coup(c) for c in r.solution))
    v = verifier(texte, [puzzle.coup_en_lettres(c) for c in r.solution])
    print(f"Arbitre : {'OK' if v.valide else 'REFUSÉ'} — {v.message}")
    if a.etapes:
        for k, pos in enumerate(puzzle.rejouer(depart, r.solution)[1:], start=1):
            print(f"\nCoup {k} : {puzzle.decrire_coup(r.solution[k - 1])}")
            print(puzzle.afficher(pos))
    return 0 if v.valide else 2


if __name__ == "__main__":
    sys.exit(main())
