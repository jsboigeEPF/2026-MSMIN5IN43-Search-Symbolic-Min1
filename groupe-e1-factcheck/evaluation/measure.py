"""Compare pipeline, vérificateur indépendant et baseline ; écrit results.md.

Usage : python evaluation/measure.py   (hors ligne)
"""

import json
from collections import Counter
from pathlib import Path

import baseline
import independent_check

HERE = Path(__file__).resolve().parent


def measure():
    published = json.loads((independent_check.DATA / "results.json").read_text(encoding="utf-8"))
    pipeline = {k: v["verdict"] for k, v in published.items()}
    expected = json.loads((HERE / "expected_tests.json").read_text(encoding="utf-8"))
    expected.pop("_note")
    columns = {"pipeline": pipeline, "verificateur": independent_check.run(),
               "baseline": baseline.run()}
    scores = {name: sum(values[k] in ok for k, ok in expected.items())
              for name, values in columns.items()}
    return columns, expected, scores


def report():
    columns, expected, scores = measure()
    ids = sorted(columns["pipeline"], key=lambda k: (k[0], int(k[1:])))
    same = sum(columns["pipeline"][k] == columns["verificateur"][k] for k in ids)
    differ = [k for k in ids if columns["pipeline"][k] != columns["baseline"][k]]
    lines = ["# Évaluation (générée par `evaluation/measure.py`)", "",
             f"- Accord pipeline / vérificateur indépendant : **{same}/{len(ids)}**.",
             f"- Cas de test notés ({len(expected)}) : pipeline **{scores['pipeline']}/{len(expected)}**, "
             f"baseline **{scores['baseline']}/{len(expected)}**.",
             f"- Verdicts différents entre pipeline et baseline : **{len(differ)}/{len(ids)}** "
             f"({', '.join(differ)}).", "",
             "| Id | Attendu | Pipeline | Vérificateur | Baseline |", "|---|---|---|---|---|"]
    for k in ids:
        lines.append(f"| {k} | {' ou '.join(expected.get(k, [])) or '—'} | "
                     + " | ".join(columns[c][k] for c in columns) + " |")
    lines += ["", "## Répartition des verdicts", ""]
    for name, values in columns.items():
        lines.append(f"- {name} : " + ", ".join(f"{v} {n}" for v, n in sorted(Counter(values.values()).items())))
    lines += ["", "## Limites", "",
              "- A1 à A10 n'ont pas de verdict de référence annoté à l'aveugle : la différence avec la baseline n'est pas une mesure de justesse.",
              "- Huit cas notés seulement, rédigés par le même auteur que le pipeline : pas de généralisation possible.",
              "- Le vérificateur est indépendant par le code, pas par l'auteur ni par les règles : il détecte des erreurs de programmation, pas de mauvaises règles.",
              "- Vérificateur et baseline lisent le même cache : une erreur de requête ou de Wikidata leur échappe.",
              "- La baseline est simulée à partir du cache.",
              "- L'historique Git ne prouve pas que les comportements attendus précèdent les requêtes.", ""]
    (HERE / "results.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    report()
