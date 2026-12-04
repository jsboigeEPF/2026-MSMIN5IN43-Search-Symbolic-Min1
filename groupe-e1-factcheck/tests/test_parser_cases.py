"""Phrases d'évaluation de l'analyseur (rédigées par un agent)."""

import json

import pytest

from factcheck.export_web import ROOT
from factcheck.parse import parse
from factcheck.parser_eval import score


@pytest.mark.parametrize("name", ["parser_cases.json", "parser_holdout.json"])
def test_no_false_reading_and_no_wrong_refusal(name):
    cases = json.loads((ROOT / "evaluation" / name).read_text(encoding="utf-8"))
    result = score(parse, cases)
    assert (result["fausses"], result["refus_a_tort"]) == ([], [])
