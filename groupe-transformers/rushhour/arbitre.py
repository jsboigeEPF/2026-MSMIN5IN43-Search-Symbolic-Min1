"""Arbitre indépendant : rejoue une solution et vérifie chaque coup.

Ce module n'importe volontairement PAS le moteur (``rushhour.jeu``) : il relit
la grille texte avec son propre code et simule les glissements case par case
sur un simple tableau de caractères. Une erreur dans le moteur ou dans un
solveur ne peut donc pas « se valider elle-même ».

Entrée : la grille de départ au format texte et une liste de coups
``(lettre, déplacement)`` ; un déplacement positif va vers la droite (véhicule
horizontal) ou vers le bas (véhicule vertical).
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isqrt


@dataclass
class Verdict:
    valide: bool
    message: str
    nb_coups: int
    coup_fautif: int | None = None  # numéro (à partir de 1) du coup refusé

    def __bool__(self) -> bool:
        return self.valide


def _lire(texte: str) -> list[list[str]]:
    brut = "".join(ch for ch in texte if not ch.isspace() and ch != "/")
    n = isqrt(len(brut))
    if n * n != len(brut):
        raise ValueError("la grille n'est pas carrée")
    brut = brut.replace("o", ".").replace("#", "x")
    return [list(brut[ligne * n:(ligne + 1) * n]) for ligne in range(n)]


def _cases(grille: list[list[str]], lettre: str) -> list[tuple[int, int]]:
    return [(ligne, col)
            for ligne, rangee in enumerate(grille)
            for col, ch in enumerate(rangee) if ch == lettre]


def verifier(texte_initial: str, coups) -> Verdict:
    """Rejoue ``coups`` depuis ``texte_initial`` et dit si c'est une solution."""
    try:
        grille = _lire(texte_initial)
    except ValueError as e:
        return Verdict(False, f"grille illisible : {e}", 0)
    n = len(grille)
    coups = list(coups)

    rouge = _cases(grille, "A")
    if len(rouge) < 2 or len({ligne for ligne, _ in rouge}) != 1:
        return Verdict(False, "la voiture rouge 'A' est absente ou n'est pas horizontale", 0)

    for k, coup in enumerate(coups, start=1):
        try:
            lettre, delta = coup
        except (TypeError, ValueError):
            return Verdict(False, f"coup {k} : format illisible {coup!r}", len(coups), k)
        if not isinstance(delta, int) or delta == 0:
            return Verdict(False, f"coup {k} : déplacement {delta!r} invalide", len(coups), k)
        cases = _cases(grille, lettre) if isinstance(lettre, str) and lettre.isalpha() else []
        if not cases:
            return Verdict(False, f"coup {k} : véhicule {lettre!r} inexistant", len(coups), k)

        horizontal = len({ligne for ligne, _ in cases}) == 1
        sens = 1 if delta > 0 else -1
        dl, dc = (0, sens) if horizontal else (sens, 0)
        for _ in range(abs(delta)):
            tete = max(cases, key=lambda lc: lc[0] * dl + lc[1] * dc)
            queue = min(cases, key=lambda lc: lc[0] * dl + lc[1] * dc)
            cible = (tete[0] + dl, tete[1] + dc)
            if not (0 <= cible[0] < n and 0 <= cible[1] < n):
                return Verdict(False, f"coup {k} : {lettre} sort de la grille", len(coups), k)
            occupant = grille[cible[0]][cible[1]]
            if occupant != ".":
                quoi = "un mur" if occupant == "x" else f"le véhicule {occupant}"
                return Verdict(False, f"coup {k} : {lettre} percute {quoi}", len(coups), k)
            grille[queue[0]][queue[1]] = "."
            grille[cible[0]][cible[1]] = lettre
            cases = [c for c in cases if c != queue] + [cible]

    if max(col for _, col in _cases(grille, "A")) != n - 1:
        return Verdict(False, "la voiture rouge n'a pas atteint la sortie", len(coups))
    return Verdict(True, f"solution valide en {len(coups)} coups", len(coups))
