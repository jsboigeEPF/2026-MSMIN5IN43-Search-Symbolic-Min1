"""Mesure l'analyseur de phrases, avant et après les règles de refus.

Usage : PYTHONPATH=src python -m factcheck.parser_eval     (écrit evaluation/parser_results.md)

« Avant » est l'analyseur du commit BEFORE, relu avec git (nécessite un clone).
Une « fausse lecture » est une lecture complète (grandeur et valeur), donc proposée à
la vérification, alors qu'un refus ou une autre lecture était attendu.
"""

import json
import subprocess
import types

from factcheck.export_web import ROOT
from factcheck.parse import parse

BEFORE = "b0e21d3"
FROZEN = "1d7eb1f"  # règles figées avant l'écriture du jeu de contrôle
SETS = (("Jeu de mise au point", "parser_cases.json"), ("Jeu de contrôle", "parser_holdout.json"))


def previous_parser(commit=BEFORE):
    def source(name):
        return subprocess.run(["git", "show", f"{commit}:./src/factcheck/{name}"], cwd=ROOT,
                              check=True, capture_output=True, text=True).stdout

    dates, old = types.ModuleType("old_dates"), types.ModuleType("old_parse")
    exec(source("dates.py"), dates.__dict__)
    old.KINDS = dates.KINDS
    exec(source("parse.py").replace("from factcheck.dates import KINDS", ""), old.__dict__)
    return old.parse


def score(parser, cases):
    """Compte les lectures justes, les fausses lectures et les refus à tort."""
    counts = {"justes": 0, "fausses": [], "refus_a_tort": []}
    for case in cases:
        found = parser(case["phrase"])
        read = (None if found["propriete"] is None or found["valeur"] is None
                else [found["propriete"], found["valeur"], found["annee"]])
        expected = None if case["attendu"] == "refus" else case["attendu"]
        if read == expected:
            counts["justes"] += 1
        else:
            counts["refus_a_tort" if read is None else "fausses"].append(case["phrase"])
    return counts


def main():
    lines = ["# Évaluation de l'analyseur (générée par `factcheck.parser_eval`)", "",
             "Phrases et comportements attendus **rédigés par un agent (Claude Code)**, l'auteur des "
             "règles : ce n'est pas une mesure indépendante, ni un échantillon de phrases réelles.",
             "Le jeu de mise au point a guidé les règles ; il contient aussi les phrases relevées "
             "par un audit. Le jeu de contrôle a été écrit, selon l'agent, après les règles du "
             f"commit `{FROZEN}` (« règles figées »), mais l'historique Git ne le prouve pas : "
             "il ne démontre pas que ces phrases étaient non vues.",
             "Les trous trouvés ont ensuite été corrigés : le résultat « actuel » n'a aucune "
             "valeur de contrôle.", "",
             f"« Avant » : commit `{BEFORE}`. Une fausse lecture est proposée à la vérification et "
             "peut produire un faux verdict si elle est validée sans correction.", "",
             "| Jeu | Analyseur | Justes | Fausses lectures | Refus à tort |", "|---|---|---|---|---|"]
    details = []
    old, frozen = previous_parser(), previous_parser(FROZEN)
    for title, name in SETS:
        cases = json.loads((ROOT / "evaluation" / name).read_text(encoding="utf-8"))
        total = len(cases)
        for label, parser in (("avant", old), ("règles figées", frozen), ("actuel", parse)):
            result = score(parser, cases)
            wrong = len(result["fausses"])
            lines.append(f"| {title} ({total}) | {label} | {result['justes']}/{total} | "
                         f"{wrong}/{total} ({wrong / total:.0%}) | {len(result['refus_a_tort'])} |")
            if label != "avant":
                details += [f"- {label}, {title.lower()}, fausse lecture : « {s} »"
                            for s in result["fausses"]]
                details += [f"- {label}, {title.lower()}, refus à tort : « {s} »"
                            for s in result["refus_a_tort"]]
    lines += ["", "## Erreurs relevées", ""] + (details or ["Aucune sur ces phrases."])
    (ROOT / "evaluation" / "parser_results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
