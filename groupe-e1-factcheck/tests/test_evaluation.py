"""Le vérificateur indépendant doit retrouver les verdicts publiés."""

import ast
from pathlib import Path

import independent_check
from measure import measure

EVALUATION = Path(__file__).resolve().parents[1] / "evaluation"


def test_independent_check_agrees_with_published_results():
    columns, _, _ = measure()
    assert columns["verificateur"] == columns["pipeline"]


def test_evaluation_code_does_not_import_the_pipeline():
    for path in EVALUATION.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = ([a.name for a in node.names] if isinstance(node, ast.Import)
                     else [node.module or ""] if isinstance(node, ast.ImportFrom) else [])
            assert not any(n.startswith("factcheck") for n in names), path.name


def test_check_detects_a_wrong_value():
    spec = {"type": "valeur", "entite": "Q1", "propriete": "P1", "valeur": 100}
    facts = {("Q1", "P1"): [{"v": 200.0, "rank": "NormalRank", "date": "", "partial": False}]}
    assert independent_check.check(spec, facts, {}, {}) == "infirme"


def test_check_applies_the_old_series_rule():
    spec = {"type": "valeur", "entite": "Q1", "propriete": "P1", "valeur": 150}
    facts = {("Q1", "P1"): [{"v": v, "rank": "NormalRank", "date": d, "partial": False}
                            for v, d in ((100.0, "2021-01-01"), (80.0, "2019-01-01"))]}
    assert independent_check.check(spec, facts, {}, {}, 2026) == "inverifiable"
    assert independent_check.check(spec, facts, {}, {}, 2024) == "infirme"
    single = {key: values[:1] for key, values in facts.items()}
    assert independent_check.check(spec, single, {}, {}, 2026) == "infirme"
    people = {("Q1", "P1082"): single[("Q1", "P1")]}
    volatile = {**spec, "propriete": "P1082"}
    assert independent_check.check(volatile, people, {}, {}, 2026) == "inverifiable"
    assert independent_check.check({**volatile, "valeur": 200}, people, {}, {}, 2026) == "infirme"
