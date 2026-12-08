"""Harnais de benchmark reproductible : méthodes x instances -> CSV.

Chaque exécution tourne dans un processus séparé tué au-delà de `timeout * 1.5 + 5` s, afin
qu'un solveur qui ne rend pas la main ne bloque pas toute la campagne (statut "killed").
Toute coloration rendue est re-vérifiée ici par `verifier.verify_coloring` (colonne `valid`).

Usage : python -m cartago.benchmark --experiment main --suite quick --timeout 10 --out results/main_quick.csv
"""
from __future__ import annotations

import argparse
import multiprocessing as mp
import time
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from . import generators as gen
from .baselines import dsatur, first_fit, greedy_clique, largest_first, num_colors, random_order_first_fit
from .chromatic import chromatic_number
from .exact import exact_dsatur
from .graph import Graph
from .verifier import verify_coloring


@dataclass(frozen=True)
class Method:
    name: str
    kind: str  # "baseline" | "exact" | "z3"
    strategy: str = ""
    encoding: str = ""
    symmetry: str = ""

    @staticmethod
    def z3(strategy: str, encoding: str, symmetry: str) -> "Method":
        return Method(f"z3[{strategy}/{encoding}/{symmetry}]", "z3", strategy, encoding, symmetry)


BASELINES = [
    Method("first_fit", "baseline"),
    Method("first_fit_random_best10", "baseline"),
    Method("largest_first", "baseline"),
    Method("dsatur", "baseline"),
]
EXACT = Method("exact_dsatur_bb", "exact")


def experiment_methods(name: str) -> list[Method]:
    if name == "main":
        return BASELINES + [EXACT, Method.z3("dichotomy", "int", "clique_prec"),
                            Method.z3("dichotomy", "onehot", "clique_prec")]
    if name == "ablation":  # encodage x symétrie, stratégie fixée
        return [Method.z3("dichotomy", e, s) for e in ("int", "onehot", "bv")
                for s in ("none", "v0", "clique", "clique_prec")]
    if name == "strategies":  # stratégie, encodage/symétrie fixés
        return [Method.z3(s, "int", "clique_prec") for s in ("linear_up", "linear_down", "dichotomy", "optimize")]
    raise ValueError(f"expérience inconnue : {name}")


def build_suite(name: str, raw_dir=None) -> list[Graph]:
    """Instances. 'tiny' (tests), 'quick' (minutes), 'full' (campagne du rapport)."""
    from . import fetch_dimacs as fd

    gs: list[Graph] = [gen.petersen()]
    if name == "tiny":
        return gs + [gen.mycielski_k(4), gen.queen(5), gen.radio_interference_graph(30, 0, shadowing_db=8.0), gen.gnp(20, 0.3, 0)]
    sizes = (50, 100) if name == "quick" else (50, 100, 200, 400)
    seeds = (0, 1) if name == "quick" else (0, 1, 2)
    for n in sizes:
        for clusters in (0, 4):
            for s in seeds:
                gs.append(gen.radio_interference_graph(n, s, clusters=clusters, shadowing_db=8.0))
    for n, p in ((30, 0.5), (50, 0.5), (70, 0.5), (50, 0.1), (50, 0.9)) if name == "full" else ((30, 0.5), (50, 0.5)):
        for s in seeds:
            gs.append(gen.gnp(n, p, s))
    for n in (50, 200) if name == "quick" else (50, 200, 500):
        gs.append(gen.apollonian(n, 0))
    kw = {} if raw_dir is None else {"raw_dir": raw_dir}
    dimacs = fd.available(**kw)
    # Familles à chi connu : générées seulement si leur jumeau DIMACS n'est pas téléchargé
    # (myciel{k-1} = M_k, queenQ_Q), pour ne jamais benchmarker deux fois la même instance.
    for k in (4, 5, 6) if name == "quick" else (4, 5, 6, 7, 8):
        if f"myciel{k - 1}" not in dimacs:
            gs.append(gen.mycielski_k(k))
    for q in (5, 6, 7) if name == "quick" else (5, 6, 7, 8):
        if f"queen{q}_{q}" not in dimacs:
            gs.append(gen.queen(q))
    for nm in dimacs:
        if not (name == "quick" and nm in ("le450_5a", "mulsol.i.1", "miles500")):
            gs.append(fd.load(nm, **kw))
    names = [g.name for g in gs]
    assert len(names) == len(set(names)), "noms d'instances en double dans la suite"
    return gs


def _run(g: Graph, m: Method, timeout: float) -> dict:
    """Exécute une méthode ; retourne un dict avec colors/lower/upper/status."""
    t0 = time.perf_counter()
    if m.kind == "baseline":
        if m.name == "first_fit":
            col = first_fit(g)
        elif m.name == "largest_first":
            col = largest_first(g)
        elif m.name == "dsatur":
            col = dsatur(g)
        else:
            col = min((random_order_first_fit(g, s) for s in range(10)), key=num_colors)
        return dict(colors=col, lower=len(greedy_clique(g)) if g.n else 0, upper=num_colors(col),
                    status="heuristic", seconds=time.perf_counter() - t0)
    if m.kind == "exact":
        r = exact_dsatur(g, time_limit=timeout)
        return dict(colors=r.colors, lower=r.k if r.optimal else len(greedy_clique(g)), upper=r.k,
                    status="optimal" if r.optimal else "timeout", seconds=r.seconds, nodes=r.nodes)
    r = chromatic_number(g, m.strategy, m.encoding, m.symmetry, timeout_s=timeout)
    return dict(colors=r.colors, lower=r.lower, upper=r.upper, status=r.status, seconds=r.seconds,
                calls=len(r.calls))


# "fork" n'existe pas sous Windows : on y utilise "spawn", qui relance un interpréteur et exige
# que tout ce qui est transmis au processus fils soit sérialisable (pickle).
START_METHOD = "fork" if "fork" in mp.get_all_start_methods() else "spawn"


def _worker(q, run, g, m, timeout):
    try:
        q.put(run(g, m, timeout))
    except Exception as e:  # noqa: BLE001 - le harnais consigne l'erreur au lieu de planter
        q.put(dict(error=f"{type(e).__name__}: {e}"))


def run_one(g: Graph, m: Method, timeout: float) -> dict:
    ctx = mp.get_context(START_METHOD)
    q = ctx.Queue()
    p = ctx.Process(target=_worker, args=(q, _run, g, m, timeout))
    t0 = time.perf_counter()
    p.start()
    hard = timeout * 1.5 + 5
    out = None
    try:
        out = q.get(timeout=hard)
    except Exception:  # noqa: BLE001
        pass
    if p.is_alive():
        p.kill()
    p.join()
    wall = time.perf_counter() - t0
    row = dict(instance=g.name, family=g.meta.get("family", "?"), n=g.n, m=g.m,
               density=round(g.density(), 4), method=m.name, kind=m.kind, strategy=m.strategy,
               encoding=m.encoding, symmetry=m.symmetry, timeout_s=timeout, wall_s=round(wall, 4),
               known_chi=g.meta.get("known_chi"))
    if out is None:
        return {**row, "status": "killed", "valid": False, "lower": None, "upper": None, "seconds": wall}
    if "error" in out:
        return {**row, "status": "error", "valid": False, "lower": None, "upper": None,
                "seconds": wall, "error": out["error"]}
    rep = verify_coloring(g.n, g.edges, out.pop("colors"))
    out["seconds"] = round(out["seconds"], 4)
    return {**row, **out, "valid": rep.valid, "colors_used": rep.num_colors}


def run_campaign(graphs: list[Graph], methods: list[Method], timeout: float, verbose=True) -> pd.DataFrame:
    rows = []
    for g in graphs:
        for m in methods:
            r = run_one(g, m, timeout)
            rows.append(r)
            if verbose:
                print(f"{g.name:28s} {m.name:38s} {r['status']:9s} lb={r.get('lower')} ub={r.get('upper')} "
                      f"{r['seconds']:.2f}s valid={r['valid']}", flush=True)
    return add_reference(pd.DataFrame(rows))


def add_reference(df: pd.DataFrame) -> pd.DataFrame:
    """Ajoute `chi_ref` (optimum prouvé par au moins une méthode, sinon valeur de la source) et
    `gap` = couleurs utilisées - chi_ref. `chi_ref_source` dit d'où vient la référence."""
    df = df.copy()
    proven = df[(df.status == "optimal") & df.valid].groupby("instance").upper.min()
    best_ub = df[df.valid].groupby("instance").upper.min()
    ref, src = [], []
    for _, r in df.iterrows():
        if r.instance in proven.index:
            ref.append(proven[r.instance]); src.append("prouvé (>=1 méthode)")
        elif pd.notna(r.known_chi):
            ref.append(r.known_chi); src.append("source DIMACS")
        else:
            ref.append(best_ub.get(r.instance)); src.append("meilleure borne sup. (non prouvée)")
    df["chi_ref"], df["chi_ref_source"] = ref, src
    df["gap"] = df["upper"] - df["chi_ref"]
    return df


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--experiment", default="main", choices=("main", "ablation", "strategies"))
    ap.add_argument("--suite", default="quick", choices=("tiny", "quick", "full"))
    ap.add_argument("--timeout", type=float, default=10.0)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    df = run_campaign(build_suite(args.suite), experiment_methods(args.experiment), args.timeout)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False)
    print(f"-> {args.out} ({len(df)} lignes)")


if __name__ == "__main__":
    main()
