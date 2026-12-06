"""Vérificateur indépendant des colorations.

Ce module n'importe NI z3 NI aucun solveur NI le reste du paquet : il ne dépend que de la
bibliothèque standard et recompte les contraintes à partir des données brutes
(n, liste d'arêtes, liste de couleurs). Il sert d'arbitre pour toutes les méthodes
(glouton, DSATUR, encodages Z3).
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Report:
    valid: bool
    num_colors: int  # nombre de couleurs distinctes réellement utilisées
    monochrome_edges: list[tuple[int, int]]
    uncolored: list[int]  # sommets absents, None ou négatifs
    out_of_range: list[int]  # sommets dont la couleur dépasse max_colors (si fourni)
    problems: list[str]

    def __bool__(self) -> bool:
        return self.valid


def verify_coloring(n: int, edges, colors, max_colors: int | None = None) -> Report:
    """Recompte les violations d'une coloration.

    Valide ssi : len(colors) == n, toute couleur est un entier >= 0 (et < max_colors si
    donné), et aucune arête n'a deux extrémités de même couleur. Ne lève jamais d'exception
    sur une coloration mal formée : le problème est consigné dans `problems`.
    """
    problems: list[str] = []
    if len(colors) != n:
        problems.append(f"longueur {len(colors)} != nombre de sommets {n}")
    uncolored: list[int] = []
    out_of_range: list[int] = []
    for v in range(n):
        c = colors[v] if v < len(colors) else None
        if isinstance(c, bool) or not isinstance(c, int) or c < 0:
            uncolored.append(v)
        elif max_colors is not None and c >= max_colors:
            out_of_range.append(v)
    mono: list[tuple[int, int]] = []
    for u, v in edges:
        if not (0 <= u < n and 0 <= v < n):
            problems.append(f"arête ({u},{v}) hors plage")
            continue
        if u == v:
            problems.append(f"boucle sur {u}")
            continue
        cu = colors[u] if u < len(colors) else None
        cv = colors[v] if v < len(colors) else None
        if cu is not None and cu == cv and u not in uncolored and v not in uncolored:
            mono.append((min(u, v), max(u, v)))
    used = {colors[v] for v in range(min(n, len(colors))) if v not in uncolored}
    if uncolored:
        problems.append(f"{len(uncolored)} sommet(s) sans couleur valide")
    if mono:
        problems.append(f"{len(mono)} arête(s) monochrome(s)")
    if out_of_range:
        problems.append(f"{len(out_of_range)} sommet(s) avec couleur >= {max_colors}")
    return Report(not problems, len(used), mono, uncolored, out_of_range, problems)


def verify_clique(edges, vertices) -> bool:
    """Vrai ssi `vertices` (sans doublon) est une clique : certifie chi(G) >= len(vertices)."""
    vs = list(vertices)
    if len(set(vs)) != len(vs):
        return False
    es = {(min(u, v), max(u, v)) for u, v in edges}
    return all((min(a, b), max(a, b)) in es for i, a in enumerate(vs) for b in vs[i + 1 :])
