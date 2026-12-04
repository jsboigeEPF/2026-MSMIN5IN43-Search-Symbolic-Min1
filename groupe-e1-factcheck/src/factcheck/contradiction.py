"""Résumé de l'étude Nil / Amazone, calculé uniquement à partir du cache."""

import json
import re

from factcheck import queries, revisions
from factcheck.client import SparqlClient
from factcheck.export_web import ROOT
from factcheck.history import ITEMS

_VALUE = re.compile(r"Property:P2043\]\]: ([\d,]+(?:\.\d+)?)")


def current_values(rows):
    """Déclarations actuelles (km, rang préféré ou non) du Nil et de l'Amazone."""
    found = {}
    for r in rows:
        qid = r["item"]["value"].rsplit("/", 1)[-1]
        if qid in ITEMS:
            found[r["statement"]["value"]] = {
                "fleuve": ITEMS[qid], "km": float(r["value"]["value"]) / 1000,
                "prefere": r["rank"]["value"].endswith("PreferredRank")}
    return sorted(found.values(), key=lambda s: (s["fleuve"], s["km"]))


def first_appearances(history, minimum=5000):
    """Première révision connue citant chaque longueur (au moins ``minimum`` km)."""
    events = []
    for qid, name in ITEMS.items():
        seen = set()
        for match in sorted(history[qid]["matches"], key=lambda m: m["revid"]):
            value = _VALUE.search(match["comment"])
            if not value:
                continue
            km = float(value[1].replace(",", ""))
            if km >= minimum and km not in seen:
                seen.add(km)
                events.append({"date": match["date"], "fleuve": name, "km": km,
                               "revid": match["revid"]})
    return sorted(events, key=lambda e: e["revid"])


def summary(client=None):
    client = client or SparqlClient()  # hors ligne
    history = json.loads((ROOT / "data" / "history.json").read_text(encoding="utf-8"))
    return {"actuel": current_values(client.query(queries.RIVERS)["rows"]),
            "historique": first_appearances(history),
            **revisions.study(revisions.load(client))}
