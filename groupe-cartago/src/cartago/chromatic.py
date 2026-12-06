"""Recherche du nombre chromatique avec bornes prouvées.

Invariant maintenu par toutes les stratégies : `lower <= chi(G) <= upper`, où
  - `upper` est le nombre de couleurs d'une coloration RÉELLEMENT trouvée et vérifiée ;
  - `lower` vient de la clique gloutonne (certificat) ou d'une réponse UNSAT de Z3 pour lower-1.
`optimal` est vrai si et seulement si lower == upper. Un timeout laisse un écart honnête
(lower < upper, statut "timeout") : on ne déclare jamais l'optimum sans preuve.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import z3

from .baselines import dsatur, greedy_clique, num_colors
from .graph import Graph
from .verifier import verify_clique, verify_coloring
from .z3_models import KResult, solve_k

STRATEGIES = ("linear_up", "linear_down", "dichotomy", "optimize")


@dataclass
class ChromaticResult:
    strategy: str
    encoding: str
    symmetry: str
    lower: int
    upper: int
    colors: list[int]  # meilleure coloration vérifiée (celle de `upper` couleurs)
    optimal: bool
    status: str  # "optimal" | "timeout"
    seconds: float
    calls: list[tuple[int, str, float]] = field(default_factory=list)  # (k, statut, secondes)
    clique: list[int] = field(default_factory=list)


def _compact(colors: list[int]) -> list[int]:
    mapping = {c: i for i, c in enumerate(sorted(set(colors)))}
    return [mapping[c] for c in colors]


def chromatic_number(
    g: Graph,
    strategy: str = "dichotomy",
    encoding: str = "int",
    symmetry: str = "clique_prec",
    timeout_s: float = 60.0,
    per_call_timeout_s: float | None = None,
    seed: int = 0,
) -> ChromaticResult:
    """Cherche chi(G) par `strategy`, avec un budget global `timeout_s` (secondes)."""
    if strategy not in STRATEGIES:
        raise ValueError(f"stratégie inconnue : {strategy}")
    t0 = time.perf_counter()
    deadline = t0 + timeout_s
    clique = greedy_clique(g)
    assert verify_clique(g.edges, clique)
    lo = len(clique)
    best = _compact(dsatur(g)) if g.n else []
    hi = num_colors(best) if g.n else 0
    calls: list[tuple[int, str, float]] = []

    def finish() -> ChromaticResult:
        rep = verify_coloring(g.n, g.edges, best, max_colors=hi if g.n else None)
        assert rep.valid and (g.n == 0 or rep.num_colors <= hi), rep.problems
        return ChromaticResult(
            strategy, encoding, symmetry, lo, hi, best, lo >= hi,
            "optimal" if lo >= hi else "timeout", time.perf_counter() - t0, calls, clique,
        )

    def remaining() -> float:
        r = deadline - time.perf_counter()
        return r if per_call_timeout_s is None else min(r, per_call_timeout_s)

    def ask(k: int) -> KResult | None:
        if remaining() <= 0:
            return None
        r = solve_k(g, k, encoding, symmetry, timeout_s=remaining(), seed=seed, clique=clique)
        calls.append((k, r.status, r.seconds))
        return r

    if lo >= hi:
        return finish()

    if strategy == "optimize":
        res = _optimize(g, encoding_budget=max(remaining(), 0.001), lo=lo, hi=hi, clique=clique, seed=seed)
        calls.append((res[0] if res else -1, "optimize-" + ("sat" if res else "unknown"), time.perf_counter() - t0))
        if res:
            k, colors = res
            best, hi = colors, k
            lo = hi  # Optimize a prouvé l'optimalité de l'objectif
        return finish()

    if strategy == "linear_up":
        for k in range(lo, hi):
            r = ask(k)
            if r is None or r.status == "unknown":
                break
            if r.status == "sat":
                best, hi = _compact(r.colors), num_colors(r.colors)
                lo = hi  # tous les k' < k étaient UNSAT
                break
            lo = k + 1
    elif strategy == "linear_down":
        while lo < hi:
            r = ask(hi - 1)
            if r is None or r.status == "unknown":
                break
            if r.status == "sat":
                best, hi = _compact(r.colors), num_colors(r.colors)
            else:
                lo = hi  # hi-1 UNSAT => chi >= hi
    else:  # dichotomy
        while lo < hi:
            mid = (lo + hi) // 2
            r = ask(mid)
            if r is None or r.status == "unknown":
                break
            if r.status == "sat":
                best, hi = _compact(r.colors), num_colors(r.colors)
            else:
                lo = mid + 1
    return finish()


def _optimize(g: Graph, encoding_budget: float, lo: int, hi: int, clique: list[int], seed: int):
    """Z3 Optimize : minimise la couleur maximale (encodage entier, clique fixée).

    Retourne (k, coloration) si Z3 termine dans le budget, sinon None.
    """
    n = g.n
    C = [z3.Int(f"C{v}") for v in range(n)]
    M = z3.Int("M")
    opt = z3.Optimize()
    opt.set("timeout", max(1, int(encoding_budget * 1000)))
    opt.set("random_seed", seed)
    for v in range(n):
        opt.add(C[v] >= 0, C[v] <= M)
    opt.add(M >= lo - 1, M <= hi - 1)
    for u, v in g.edges:
        opt.add(C[u] != C[v])
    for i, v in enumerate(clique):
        opt.add(C[v] == i)
    opt.minimize(M)
    if opt.check() != z3.sat:
        return None
    m = opt.model()
    colors = [m.eval(C[v], model_completion=True).as_long() for v in range(n)]
    return num_colors(colors), _compact(colors)
