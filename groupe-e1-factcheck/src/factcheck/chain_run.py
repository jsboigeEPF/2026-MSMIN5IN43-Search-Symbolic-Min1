"""Lanceur de la chaîne multi-étapes, avec plafond d'envois.

Usage : PYTHONPATH=src python -m factcheck.chain_run            # hors ligne (cache)
        PYTHONPATH=src python -m factcheck.chain_run --online   # 6 envois prévus, 9 au plus

Aucun réessai. Chaque tentative HTTP est comptée dans data/state/chain_budget.json, y
compris d'un lancement à l'autre. data/results.json (verdicts publiés) n'est pas modifié.
"""

import argparse
import json

import requests

from factcheck.chain import run_chain
from factcheck.client import DATA_DIR, SparqlClient, SparqlError

LIMIT = 9


class BudgetExceeded(SparqlError):
    """Plafond d'envois atteint."""


class CountingSession:
    def __init__(self, path, limit=LIMIT, session=None):
        self.path, self.limit = path, limit
        self.session = session or requests.Session()

    def count(self):
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))["envois"]
        except FileNotFoundError:
            return 0

    def _spend(self):
        used = self.count()
        if used >= self.limit:
            raise BudgetExceeded(f"Plafond de {self.limit} envois atteint : rien n'est envoyé.")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"envois": used + 1}), encoding="utf-8")

    def post(self, *args, **kwargs):
        self._spend()
        return self.session.post(*args, **kwargs)

    def get(self, *args, **kwargs):
        self._spend()
        return self.session.get(*args, **kwargs)


def make_client(online, data=DATA_DIR, session=None):
    counting = CountingSession(data / "state" / "chain_budget.json", session=session)
    return SparqlClient(cache_dir=data / "cache", state_dir=data / "state", online=online,
                        max_retries=0, session=counting)


def publish(results, published):
    """Les verdicts publiés restent ; ceux de la chaîne sont placés à côté, écarts signalés."""
    table = {}
    for claim_id, result in results.items():
        old = published.get(claim_id, {}).get("verdict")
        table[claim_id] = {"verdict_publie": old, "chaine": result,
                           "divergence": bool(old) and result["verdict"] != "non_verifie"
                           and old != result["verdict"]}
    return table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", help="autorise les envois")
    online = parser.parse_args().online

    def read(name):
        return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))

    client = make_client(online)
    results, steps = run_chain(read("resolution.json"), client, read("classes.json"))
    table = publish(results, read("results.json"))
    for claim_id, row in table.items():
        print(claim_id, row["chaine"]["verdict"], "| publié :", row["verdict_publie"] or "—",
              "| DIVERGENCE" if row["divergence"] else "")
    print("Fédération :", steps["federation"], "| envois comptés :", client.session.count())
    if online:
        (DATA_DIR / "chain_results.json").write_text(
            json.dumps({"resultats": table, "etapes": steps}, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8")


if __name__ == "__main__":
    main()
