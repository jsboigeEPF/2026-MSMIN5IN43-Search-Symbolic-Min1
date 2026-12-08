import time

import pandas as pd

import cartago.benchmark as b
from cartago.benchmark import Method, add_reference, build_suite, experiment_methods, run_campaign, run_one
from cartago.generators import complete, gnp


def test_tiny_campaign_all_valid_and_consistent():
    df = run_campaign(build_suite("tiny", raw_dir="/nonexistent"), experiment_methods("main"), timeout=10, verbose=False)
    assert df.valid.all()
    assert not df.status.isin(["error", "killed"]).any()
    # un solveur prouvé optimal ne peut pas être battu par une heuristique
    assert (df.gap.dropna() >= 0).all()
    # tout z3 "optimal" a lower == upper
    z = df[(df.kind == "z3") & (df.status == "optimal")]
    assert (z.lower == z.upper).all()


def _sleeper(g, m, timeout):  # au niveau du module : sérialisable en mode "spawn"
    time.sleep(60)


def test_hard_kill_on_runaway_method(monkeypatch):
    monkeypatch.setattr(b, "_run", _sleeper)
    row = run_one(complete(3), Method("dsatur", "baseline"), timeout=0.1)
    assert row["status"] == "killed" and not row["valid"]
    assert row["wall_s"] < 15


def test_spawn_mode_as_on_windows(monkeypatch):
    monkeypatch.setattr(b, "START_METHOD", "spawn")
    row = run_one(complete(4), Method.z3("dichotomy", "onehot", "clique_prec"), timeout=10)
    assert row["status"] == "optimal" and row["valid"] and row["upper"] == 4


def test_reference_prefers_proved_optimum():
    df = pd.DataFrame([
        dict(instance="a", status="optimal", valid=True, upper=5, known_chi=None),
        dict(instance="a", status="heuristic", valid=True, upper=7, known_chi=None),
        dict(instance="b", status="timeout", valid=True, upper=9, known_chi=8),
    ])
    out = add_reference(df)
    assert list(out.chi_ref) == [5, 5, 8] and list(out.gap) == [0, 2, 1]


def test_suites_have_unique_instance_names():
    for suite in ("tiny", "quick", "full"):
        names = [g.name for g in build_suite(suite, raw_dir="/nonexistent")]
        assert len(names) == len(set(names)), suite
