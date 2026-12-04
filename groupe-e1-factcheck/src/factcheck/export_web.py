"""Génère web/results.js à partir des affirmations et des résultats disponibles.

Un fichier .js (et non .json) permet d'ouvrir la page par double-clic, sans serveur.
Usage : PYTHONPATH=src python -m factcheck.export_web
"""

import json
from pathlib import Path

from factcheck.client import SparqlError

ROOT = Path(__file__).resolve().parents[2]


def build(claims, results):
    """Associe à chaque affirmation son résultat, ou « non_verifie » à défaut."""
    default = {"verdict": "non_verifie", "valeur": None, "requete": None,
               "incertitudes": [], "consulte_le": None}
    return [{**default, **results.get(claim["id"], {}), **claim} for claim in claims]


def export(claims_path=ROOT / "data" / "claims_test.json",
           results_path=ROOT / "data" / "results.json",
           output=ROOT / "web" / "results.js",
           real_path=ROOT / "data" / "claims_real.json"):
    claims = []
    for path in (Path(real_path), Path(claims_path)):  # affirmations réelles en premier
        if path.exists():
            claims += json.loads(path.read_text(encoding="utf-8"))
    results_path = Path(results_path)
    results = (json.loads(results_path.read_text(encoding="utf-8"))
               if results_path.exists() else {})
    content = json.dumps(build(claims, results), ensure_ascii=False, indent=1)
    script = f"window.RESULTS = {content};\n"
    try:
        from factcheck.contradiction import summary  # import tardif : évite un cycle
        script += f"window.CONTRADICTION = {json.dumps(summary(), ensure_ascii=False)};\n"
    except (OSError, SparqlError):
        pass  # étude absente du cache : la page s'affiche sans cette section
    Path(output).write_text(script, encoding="utf-8")


if __name__ == "__main__":
    export()
