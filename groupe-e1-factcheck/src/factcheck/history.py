"""Historique des révisions d'un élément Wikidata, pour une propriété donnée.

Usage : PYTHONPATH=src python -m factcheck.history [--online]

Les noms et adresses des contributeurs ne sont ni demandés ni conservés.
Limite : seuls les résumés de modification sont lus. Une modification globale
(« wbeditentity ») qui ne cite pas la propriété passe inaperçue.
"""

import argparse
import json
import re

from factcheck.client import SparqlClient
from factcheck.export_web import ROOT

API = "https://www.wikidata.org/w/api.php"
ITEMS = {"Q3783": "Amazone", "Q3392": "Nil"}
PROPERTY = "P2043"
MAX_PAGES = 6  # 500 révisions par page

_USER_LINK = re.compile(r"\[\[\s*(?:Special:Contrib[^|\]]*|User(?:[ _]talk)?:[^|\]]*)(?:\|[^\]]*)?\]\]", re.I)
_UNDO = re.compile(r"(/\*\s*(?:undo|restore):\d*\|\|\d+\|)[^*]*?(\s*\*/)")
_IP = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b|\b(?:[0-9A-F]{1,4}:){3,}[0-9A-F:]+", re.I)
_REVERT = re.compile(r"/\*\s*(?:undo|restore)|\brevert|\brollback|\bundid\b", re.I)


def redact(comment):
    """Retire les mentions de contributeurs d'un résumé de modification."""
    comment = _USER_LINK.sub("[contributeur]", comment)
    comment = _UNDO.sub(r"\1[contributeur]\2", comment)
    return _IP.sub("[adresse]", comment)


def extract(payload, prop=PROPERTY):
    """Garde les révisions qui citent la propriété ; compte les annulations."""
    page = payload["query"]["pages"][0]
    revisions = page.get("revisions", [])
    mentions = re.compile(rf"Property:{prop}\b")
    return {
        "scanned": len(revisions),
        "reverts": sum(bool(_REVERT.search(r.get("comment", ""))) for r in revisions),
        "next": payload.get("continue", {}).get("rvcontinue"),
        "matches": [{"revid": r["revid"], "date": r["timestamp"][:10],
                     "comment": redact(r.get("comment", ""))}
                    for r in revisions if mentions.search(r.get("comment", ""))],
    }


def history(client, entity, max_pages=MAX_PAGES):
    """Parcourt l'historique, de la révision la plus récente à la plus ancienne."""
    result = {"scanned": 0, "reverts": 0, "matches": [], "complete": False}
    cursor = None
    for _ in range(max_pages):
        params = {"action": "query", "prop": "revisions", "titles": entity,
                  "rvprop": "ids|timestamp|comment", "rvlimit": "500",
                  "format": "json", "formatversion": "2", "maxlag": "5"}
        if cursor:
            params["rvcontinue"] = cursor
        page = client.get_json(API, params, extract)
        result["scanned"] += page["scanned"]
        result["reverts"] += page["reverts"]
        result["matches"] += page["matches"]
        cursor = page["next"]
        if not cursor:
            result["complete"] = True
            break
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", help="autorise les requêtes réseau")
    client = SparqlClient(online=parser.parse_args().online)
    output = {}
    for entity, name in ITEMS.items():
        output[entity] = found = history(client, entity)
        print(f"{name} ({entity}) : {found['scanned']} révisions lues, complet={found['complete']}, "
              f"{found['reverts']} annulations, {len(found['matches'])} sur {PROPERTY}")
        for match in reversed(found["matches"]):
            print(f"   {match['date']} {match['revid']} {match['comment']}")
    (ROOT / "data" / "history.json").write_text(
        json.dumps(output, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
