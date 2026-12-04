from factcheck.contradiction import first_appearances, summary


def test_first_appearance_only():
    def match(revid, km):
        return {"revid": revid, "date": "2020-01-01", "comment": f"[[Property:P2043]]: {km} kilometre"}

    history = {"Q3783": {"matches": [match(3, "6,992.15"), match(2, "6,992.15"), match(1, "1,445")]},
               "Q3392": {"matches": []}}
    assert [(e["km"], e["revid"]) for e in first_appearances(history)] == [(6992.15, 2)]


def test_cached_case_study_flips_with_rank():
    values = summary()["actuel"]
    preferred = {v["fleuve"]: v["km"] for v in values if v["prefere"]}
    assert preferred["Nil"] > preferred["Amazone"]
    assert max(v["km"] for v in values if v["fleuve"] == "Amazone") > preferred["Nil"]
