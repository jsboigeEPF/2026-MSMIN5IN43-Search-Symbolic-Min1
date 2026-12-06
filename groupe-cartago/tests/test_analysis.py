import pandas as pd

from cartago.analysis import common_proved, failures, soundness_report, summary


def _df():
    return pd.DataFrame([
        dict(instance="a", family="radio", n=5, method="z3", status="optimal", valid=True, lower=3, upper=3, gap=0, seconds=1.0, known_chi=3, chi_ref=3, chi_ref_source="x"),
        dict(instance="a", family="radio", n=5, method="dsatur", status="heuristic", valid=True, lower=2, upper=4, gap=1, seconds=0.0, known_chi=3, chi_ref=3, chi_ref_source="x"),
        dict(instance="b", family="gnp", n=5, method="z3", status="timeout", valid=True, lower=2, upper=5, gap=0, seconds=9.0, known_chi=None, chi_ref=5, chi_ref_source="y"),
        dict(instance="b", family="gnp", n=5, method="dsatur", status="heuristic", valid=True, lower=2, upper=5, gap=0, seconds=0.0, known_chi=None, chi_ref=5, chi_ref_source="y"),
    ])


def test_summary_counts():
    s = summary(_df())
    assert s.loc["z3", "optimum_prouve"] == 1 and s.loc["z3", "timeouts"] == 1
    assert s.loc["dsatur", "ecart_max"] == 1


def test_common_proved_excludes_unproved_instances():
    assert common_proved(_df()) == []  # dsatur n'est jamais "optimal"
    assert common_proved(_df()[_df().method == "z3"]) == ["a"]


def test_failures_lists_only_runs_without_proof():
    assert list(failures(_df()).instance) == ["b"]


def test_soundness_flags_contradicted_proof():
    d = _df()
    assert soundness_report(d)["preuves_contredites"] == 0
    d.loc[len(d)] = dict(instance="a", family="radio", n=5, method="evil", status="heuristic", valid=True, lower=1, upper=2, gap=-1, seconds=0, known_chi=3, chi_ref=3, chi_ref_source="x")
    r = soundness_report(d)
    assert r["preuves_contredites"] == 1 and r["ecarts_negatifs"] == 1


def test_notebook_has_no_error_outputs_and_is_executed():
    import json
    import pathlib

    nb = json.loads((pathlib.Path(__file__).parents[1] / "notebooks/synthese.ipynb").read_text())
    code = [c for c in nb["cells"] if c["cell_type"] == "code"]
    assert code and all(c.get("execution_count") for c in code), "notebook non exécuté"
    assert not [o for c in code for o in c["outputs"] if o["output_type"] == "error"]
