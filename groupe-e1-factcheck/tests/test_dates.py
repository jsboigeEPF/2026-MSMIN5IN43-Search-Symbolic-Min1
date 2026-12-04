"""Affirmations de date : analyse et verdicts, sans réseau."""

import pytest

from factcheck.dates import judge_date
from factcheck.parse import parse


@pytest.mark.parametrize("sentence,subject,kind,year", [
    ("La révolution française a eu lieu en 1482", "révolution française", "evenement", 1482),
    ("La Révolution française a commencé en 1789.", "Révolution française", "debut", 1789),
    ("Victor Hugo est né en 1802.", "Victor Hugo", "naissance", 1802),
    ("Napoléon est mort le 5 mai 1821.", "Napoléon", "mort", 1821),
    ("La tour Eiffel a été inaugurée en 1889.", "tour Eiffel", "ouverture", 1889),
    ("La tour Eiffel a été construite en 1889.", "tour Eiffel", "creation", 1889),
])
def test_parse_dates(sentence, subject, kind, year):
    found = parse(sentence)
    assert (found["sujet"], found["propriete"], found["valeur"], found["annee"]) == (subject, kind, year, None)


def row(prop, year, rank="NormalRank", precision=11):
    return {"label": {"value": "objet"}, "prop": {"value": f"http://x/prop/{prop}"},
            "rank": {"value": f"http://x#{rank}"}, "precision": {"value": str(precision)},
            "time": {"value": f"{year}-07-14T00:00:00Z"}}


PERIOD = [row("P580", 1789), row("P582", 1799)]


@pytest.mark.parametrize("claimed,verdict", [(1482, "infirme"), (1789, "confirme"), (1793, "confirme")])
def test_event_with_duration(claimed, verdict):
    assert judge_date("evenement", "objet", claimed, PERIOD)["verdict"] == verdict


def test_start_year():
    assert judge_date("debut", "objet", 1793, PERIOD)["verdict"] == "infirme"


@pytest.mark.parametrize("rows", [[row("P569", 1800, precision=7)], [row("P569", 1802, "DeprecatedRank")],
                                  [{"label": {"value": "objet"}}]])
def test_vague_deprecated_or_missing_date(rows):
    assert judge_date("naissance", "objet", 1802, rows)["verdict"] == "inverifiable"


def test_single_bound_cannot_refute_a_later_year():
    assert judge_date("evenement", "objet", 1793, [row("P580", 1789)])["verdict"] == "inverifiable"
    assert judge_date("evenement", "objet", 1482, [row("P580", 1789)])["verdict"] == "infirme"


def test_opening_and_creation_use_distinct_properties():
    rows = [row("P571", 1887), row("P1619", 1889)]
    assert judge_date("ouverture", "objet", 1889, rows)["verdict"] == "confirme"
    assert judge_date("creation", "objet", 1889, rows)["verdict"] == "infirme"
    assert judge_date("ouverture", "objet", 1887, [row("P571", 1887)])["verdict"] == "inverifiable"
