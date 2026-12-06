"""Encodages Z3 du problème « le graphe est-il k-colorable ? » et symétries.

Encodages (`encoding`) :
  - "int"    : une variable Int C_v dans [0, k[ par sommet, contraintes C_u != C_v.
  - "onehot" : booléens x[v][c] ; exactement une couleur par sommet ; ¬x[u][c] ∨ ¬x[v][c] par arête.
  - "bv"     : un BitVec de ceil(log2 k) bits par sommet, borné par ULT k.
Symétries (`symmetry`) : permuter les k couleurs d'une coloration donne une autre coloration ;
sans coupe, le solveur explore k! fois le même espace (surtout coûteux en UNSAT).
  - "none"        : aucune coupe.
  - "v0"          : C_0 = 0 (celle du notebook Z3-11).
  - "clique"      : une clique Q (gloutonne) reçoit les couleurs 0..|Q|-1.
  - "clique_prec" : "clique" + précédence des valeurs restantes (la couleur c >= |Q| n'est
                    utilisée par un sommet que si c-1 l'est par un sommet plus petit) : brise
                    les symétries résiduelles entre les couleurs non fixées.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass

import z3

from .baselines import greedy_clique
from .graph import Graph
from .verifier import verify_coloring

ENCODINGS = ("int", "onehot", "bv")
SYMMETRIES = ("none", "v0", "clique", "clique_prec")


@dataclass
class KResult:
    k: int
    status: str  # "sat" | "unsat" | "unknown" (timeout ou abandon du solveur)
    colors: list[int] | None
    seconds: float
    encoding: str
    symmetry: str


def _build(g: Graph, k: int, encoding: str, symmetry: str, clique: list[int]):
    """Retourne (contraintes, fonction eq(v, c), fonction extract(model) -> couleurs)."""
    cons: list = []
    n = g.n
    if encoding == "int":
        C = [z3.Int(f"C{v}") for v in range(n)]
        cons += [z3.And(C[v] >= 0, C[v] < k) for v in range(n)]
        cons += [C[u] != C[v] for u, v in g.edges]
        eq = lambda v, c: C[v] == c  # noqa: E731
        extract = lambda m: [m.eval(C[v], model_completion=True).as_long() for v in range(n)]  # noqa: E731
    elif encoding == "bv":
        w = max(1, math.ceil(math.log2(k))) if k > 1 else 1
        C = [z3.BitVec(f"C{v}", w) for v in range(n)]
        if (1 << w) > k:  # bornage nécessaire seulement si k n'est pas une puissance de 2
            cons += [z3.ULT(C[v], k) for v in range(n)]
        cons += [C[u] != C[v] for u, v in g.edges]
        eq = lambda v, c: C[v] == c  # noqa: E731
        extract = lambda m: [m.eval(C[v], model_completion=True).as_long() for v in range(n)]  # noqa: E731
    elif encoding == "onehot":
        X = [[z3.Bool(f"x{v}_{c}") for c in range(k)] for v in range(n)]
        for v in range(n):
            cons.append(z3.Or(X[v]) if k else z3.BoolVal(False))
            cons += [z3.Or(z3.Not(X[v][a]), z3.Not(X[v][b])) for a in range(k) for b in range(a + 1, k)]
        cons += [z3.Or(z3.Not(X[u][c]), z3.Not(X[v][c])) for u, v in g.edges for c in range(k)]
        eq = lambda v, c: X[v][c]  # noqa: E731

        def extract(m):
            return [next(c for c in range(k) if z3.is_true(m.eval(X[v][c], model_completion=True)))
                    for v in range(n)]
    else:
        raise ValueError(f"encodage inconnu : {encoding}")

    if symmetry not in SYMMETRIES:
        raise ValueError(f"symétrie inconnue : {symmetry}")
    if symmetry == "v0" and n:
        cons.append(eq(0, 0))
    if symmetry in ("clique", "clique_prec"):
        for i, v in enumerate(clique):
            if i < k:
                cons.append(eq(v, i))
            else:  # clique plus grande que k : k-colorabilité impossible
                cons.append(z3.BoolVal(False))
                break
    if symmetry == "clique_prec":
        q = len(clique)
        in_clique = set(clique)
        rest = [v for v in range(n) if v not in in_clique]
        for pos, v in enumerate(rest):
            for c in range(q + 1, k):
                # couleur c sur v => couleur c-1 déjà utilisée par un sommet antérieur de `rest`
                cons.append(z3.Implies(eq(v, c), z3.Or([eq(u, c - 1) for u in rest[:pos]]) if pos else z3.BoolVal(False)))
    return cons, eq, extract


def solve_k(
    g: Graph,
    k: int,
    encoding: str = "int",
    symmetry: str = "none",
    timeout_s: float | None = None,
    seed: int = 0,
    clique: list[int] | None = None,
) -> KResult:
    """Décide si `g` est k-colorable. Toute coloration retournée est vérifiée indépendamment."""
    t0 = time.perf_counter()
    if clique is None:
        clique = greedy_clique(g) if symmetry in ("clique", "clique_prec") else []
    if k <= 0:
        status = "sat" if g.n == 0 else "unsat"
        return KResult(k, status, [] if g.n == 0 else None, 0.0, encoding, symmetry)
    cons, _eq, extract = _build(g, k, encoding, symmetry, clique)
    s = z3.Solver()
    s.set("random_seed", seed)
    if timeout_s is not None:
        s.set("timeout", max(1, int(timeout_s * 1000)))
    s.add(cons)
    res = s.check()
    dt = time.perf_counter() - t0
    if res == z3.sat:
        colors = extract(s.model())
        rep = verify_coloring(g.n, g.edges, colors, max_colors=k)
        if not rep.valid:  # ne doit jamais arriver : on préfère échouer bruyamment
            raise AssertionError(f"Z3 a renvoyé une coloration invalide ({encoding}/{symmetry}): {rep.problems}")
        return KResult(k, "sat", colors, dt, encoding, symmetry)
    if res == z3.unsat:
        return KResult(k, "unsat", None, dt, encoding, symmetry)
    return KResult(k, "unknown", None, dt, encoding, symmetry)
