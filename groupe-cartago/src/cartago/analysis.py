"""Agrégations des CSV de benchmark (utilisées par le notebook et testées)."""
from __future__ import annotations

import pandas as pd

FAIL = ("timeout", "killed", "error")


def summary(df: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par méthode : preuves, timeouts, écart à chi_ref, temps."""
    g = df.groupby("method")
    out = pd.DataFrame({
        "instances": g.instance.nunique(),
        "optimum_prouve": g.status.apply(lambda x: int((x == "optimal").sum())),
        "timeouts": g.status.apply(lambda x: int((x == "timeout").sum())),
        "tuees": g.status.apply(lambda x: int((x == "killed").sum())),
        "a_l_optimum_ref": g.gap.apply(lambda x: int((x == 0).sum())),
        "ecart_moyen": g.gap.mean(),
        "ecart_max": g.gap.max(),
        "temps_median_s": g.seconds.median(),
    })
    return out.round(3)


def common_proved(df: pd.DataFrame) -> list[str]:
    """Instances résolues (optimum prouvé) par TOUTES les méthodes : base d'une comparaison
    de temps équitable (on ne compare pas des temps de runs interrompus)."""
    pv = df.pivot(index="instance", columns="method", values="status")
    return list(pv.index[(pv == "optimal").all(axis=1)])


def time_on_common(df: pd.DataFrame) -> pd.DataFrame:
    common = common_proved(df)
    t = df[df.instance.isin(common)].groupby("method").seconds.agg(["median", "sum"])
    t.columns = ["temps_median_s", "temps_total_s"]
    t["instances_communes"] = len(common)
    return t.round(3)


def heuristic_gap_by_family(df: pd.DataFrame, method: str = "dsatur") -> pd.DataFrame:
    d = df[df.method == method]
    g = d.groupby("family")
    return pd.DataFrame({
        "instances": g.instance.nunique(),
        "non_optimal": g.gap.apply(lambda x: int((x > 0).sum())),
        "ecart_max": g.gap.max(),
        "ecart_moyen": g.gap.mean().round(3),
    })


def failures(df: pd.DataFrame) -> pd.DataFrame:
    """Exécutions sans preuve : bornes finales et nature de la référence."""
    f = df[df.status.isin(FAIL)]
    return f[["instance", "family", "n", "method", "status", "lower", "upper", "chi_ref",
              "chi_ref_source", "seconds"]].reset_index(drop=True)


def soundness_report(df: pd.DataFrame) -> dict:
    """Contrôles de cohérence : aucune preuve ne doit être contredite par une autre méthode."""
    ok = df[df.status != "killed"]
    g = ok.groupby("instance").agg(lb=("lower", "max"), ub=("upper", "min"))
    z = ok[ok.status == "optimal"]
    best_ub = ok.groupby("instance").upper.min()
    known = ok[ok.known_chi.notna() & (ok.status == "optimal")]
    return {
        "colorations_invalides": int((~ok.valid).sum()),
        "ecarts_negatifs": int((df.gap < 0).sum()),
        "instances_lb_sup_ub": int((g.lb > g.ub).sum()),
        "preuves_contredites": int((z.upper > z.instance.map(best_ub)).sum()),
        "optima_prouves_vs_source": (int((known.upper == known.known_chi).sum()), len(known)),
    }
