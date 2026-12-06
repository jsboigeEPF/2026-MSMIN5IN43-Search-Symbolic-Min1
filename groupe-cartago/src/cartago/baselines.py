"""Baselines sans solveur : glouton first-fit, DSATUR (Brélaz 1979) et bornes inférieures."""
from __future__ import annotations

import random

from .graph import Graph


def first_fit(g: Graph, order: list[int] | None = None) -> list[int]:
    """Glouton first-fit : chaque sommet reçoit la plus petite couleur libre."""
    adj = g.adjacency()
    color = [-1] * g.n
    for v in order if order is not None else range(g.n):
        used = {color[w] for w in adj[v] if color[w] >= 0}
        c = 0
        while c in used:
            c += 1
        color[v] = c
    return color


def largest_first(g: Graph) -> list[int]:
    """First-fit dans l'ordre des degrés décroissants (Welsh-Powell)."""
    adj = g.adjacency()
    order = sorted(range(g.n), key=lambda v: (-len(adj[v]), v))
    return first_fit(g, order)


def random_order_first_fit(g: Graph, seed: int) -> list[int]:
    order = list(range(g.n))
    random.Random(seed).shuffle(order)
    return first_fit(g, order)


def dsatur(g: Graph) -> list[int]:
    """DSATUR : colore le sommet de saturation maximale (départage : degré, puis indice)."""
    adj = g.adjacency()
    color = [-1] * g.n
    neigh_colors: list[set[int]] = [set() for _ in range(g.n)]
    for _ in range(g.n):
        v = max(
            (u for u in range(g.n) if color[u] < 0),
            key=lambda u: (len(neigh_colors[u]), len(adj[u]), -u),
        )
        c = 0
        while c in neigh_colors[v]:
            c += 1
        color[v] = c
        for w in adj[v]:
            neigh_colors[w].add(c)
    return color


def num_colors(color: list[int]) -> int:
    return len(set(color))


def greedy_clique(g: Graph) -> list[int]:
    """Plus grande clique trouvée par glouton multi-départs : borne inférieure chi >= |clique|.

    Heuristique (pas forcément maximum) : la borne est valide mais peut être stricte.
    """
    adj = g.adjacency()
    best: list[int] = []
    starts = sorted(range(g.n), key=lambda v: -len(adj[v]))
    for s in starts:
        if len(adj[s]) + 1 <= len(best):
            break  # tri décroissant : aucun départ suivant ne peut battre `best`
        clique = [s]
        cand = set(adj[s])
        while cand:
            v = max(cand, key=lambda u: (len(adj[u] & cand), -u))
            clique.append(v)
            cand &= adj[v]
        if len(clique) > len(best):
            best = clique
    return sorted(best)
