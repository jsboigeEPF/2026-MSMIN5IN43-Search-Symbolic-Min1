"""Colorateur exact sans Z3 : DSATUR en séparation-évaluation (branch & bound).

Sert (1) d'oracle pour recouper les résultats de Z3 sur de petites instances et
(2) de baseline exacte « non SMT » dans le benchmark.
"""
from __future__ import annotations

import sys
import time
from dataclasses import dataclass

from .baselines import dsatur, greedy_clique
from .graph import Graph


@dataclass
class ExactResult:
    colors: list[int]
    k: int
    optimal: bool  # True ssi l'optimalité est prouvée (arbre épuisé ou borne inf atteinte)
    nodes: int
    seconds: float


def exact_dsatur(g: Graph, time_limit: float | None = None) -> ExactResult:
    t0 = time.perf_counter()
    adj = g.adjacency()
    n = g.n
    best = dsatur(g) if n else []
    best_k = max(best) + 1 if best else 0
    lb = len(greedy_clique(g)) if n else 0
    if best_k <= lb:
        return ExactResult(best, best_k, True, 0, time.perf_counter() - t0)

    color = [-1] * n
    nodes = 0
    timed_out = False
    sys.setrecursionlimit(max(sys.getrecursionlimit(), 10 * n + 1000))

    def rec(done: int, used: int) -> bool:
        """Retourne True pour interrompre la recherche (temps ou borne inf atteinte)."""
        nonlocal best, best_k, nodes, timed_out
        nodes += 1
        if time_limit is not None and nodes % 64 == 0 and time.perf_counter() - t0 > time_limit:
            timed_out = True
            return True
        if done == n:
            best, best_k = color[:], used
            return best_k <= lb
        v, vkey = -1, None
        for u in range(n):
            if color[u] < 0:
                key = (len({color[w] for w in adj[u] if color[w] >= 0}), len(adj[u]))
                if vkey is None or key > vkey:
                    v, vkey = u, key
        forbidden = {color[w] for w in adj[v] if color[w] >= 0}
        for c in range(min(used + 1, best_k - 1)):  # c == used : ouvre une nouvelle couleur
            if c in forbidden:
                continue
            color[v] = c
            stop = rec(done + 1, max(used, c + 1))
            color[v] = -1
            if stop:
                return True
            if c >= best_k - 1:
                break
        return False

    stopped = rec(0, 0)
    optimal = (not timed_out) or best_k <= lb
    return ExactResult(best, best_k, optimal, nodes, time.perf_counter() - t0)
