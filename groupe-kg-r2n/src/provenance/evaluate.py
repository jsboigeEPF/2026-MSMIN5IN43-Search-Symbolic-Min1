"""Évaluation de la résolution (lot B, T33-T34). Protocole : README, section « Résultats et évaluation ».

    python -m provenance.evaluate sheet [affirmations.jsonl …] [--size N] [--out data/sample/gold_template.csv]
        feuille d'annotation : les contradictions dans un ordre aléatoire, à remplir par deux annotateurs
    python -m provenance.evaluate agree feuille_a.csv feuille_b.csv [--out data/sample/gold.csv]
        accord entre annotateurs ; le jeu de référence garde les items où ils sont d'accord
    python -m provenance.evaluate score [--resolved data/raw/resolved.csv] [--gold data/sample/gold.csv]
        exactitude de chaque stratégie, avec intervalle de confiance à 95 %
"""
import argparse
import csv
import math
import random
import sys
from collections import Counter
from pathlib import Path

from provenance import resolve
from provenance.claims import read_jsonl

ROOT = Path(__file__).resolve().parents[2]
FILMS = ROOT / "data/sample/films.csv"
SHEET = ROOT / "data/sample/gold_template.csv"
GOLD = ROOT / "data/sample/gold.csv"
TYPES = ("erreur", "format", "granularite", "date", "modelisation")  # typologie des contradictions (T35)
SHEET_FIELDS = ["entity_id", "title", "property", "candidates", "imdb", "wikipedia", "true_value", "type", "note"]


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(rows, path, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def annotation_sheet(claims, films, size=None, seed=0):
    """Les items en contradiction (au plus `size`), dans un ordre aléatoire à graine fixe : un annotateur
    qui s'arrête en cours de route laisse quand même un échantillon aléatoire."""
    by_id = {f["imdb_id"]: f for f in films}
    contested = sorted((key, values) for key, values in resolve.candidates(claims).items() if len(values) > 1)
    random.Random(seed).shuffle(contested)
    contested = contested[:size]
    rows = []
    for (entity_id, prop), values in contested:
        film = by_id.get(entity_id, {})
        rows.append({
            "entity_id": entity_id, "title": film.get("title", ""), "property": prop,
            "candidates": " | ".join(f"{v} ({', '.join(sorted(srcs))})" for v, srcs in sorted(values.items())),
            "imdb": f"https://www.imdb.com/title/{entity_id}/",
            "wikipedia": f"https://en.wikipedia.org/wiki/{film['enwiki'].replace(' ', '_')}" if film.get("enwiki") else "",
            "true_value": "", "type": "", "note": "",
        })
    return rows


def cohen_kappa(a, b):
    """Kappa de Cohen entre deux listes d'étiquettes de même longueur."""
    n = len(a)
    observed = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    expected = sum(ca[k] * cb[k] for k in ca) / n**2
    return 1.0 if expected == 1 else (observed - expected) / (1 - expected)


def agreement(sheet_a, sheet_b):
    """Compare deux feuilles annotées. Un item n'entre dans le jeu de référence que si les deux annotateurs
    donnent la même valeur vraie, et que cette valeur n'est pas « ? » (indécidable)."""
    b_by_key = {(r["entity_id"], r["property"]): r for r in sheet_b}
    pairs = [(a, b_by_key[(a["entity_id"], a["property"])]) for a in sheet_a
             if (a["entity_id"], a["property"]) in b_by_key and a["true_value"] and
             b_by_key[(a["entity_id"], a["property"])]["true_value"]]
    if not pairs:
        raise ValueError("aucun item annoté par les deux annotateurs")
    same = [(a, b) for a, b in pairs if a["true_value"].strip() == b["true_value"].strip()]
    gold = [{"entity_id": a["entity_id"], "property": a["property"], "true_value": a["true_value"].strip(),
             "type": a["type"] if a["type"] == b["type"] else ""}
            for a, b in same if a["true_value"].strip() != "?"]
    typed = [(a["type"], b["type"]) for a, b in pairs if a["type"] and b["type"]]
    return {
        "annotated": len(pairs),
        "value_agreement": len(same) / len(pairs),
        "type_kappa": cohen_kappa(*zip(*typed)) if typed else None,
        "gold": gold,
        "disagreements": [(a["entity_id"], a["property"], a["true_value"], b["true_value"])
                          for a, b in pairs if (a, b) not in same],
    }


def wilson(k, n, z=1.96):
    """Intervalle de confiance de Wilson à 95 % pour une proportion k/n."""
    if n == 0:
        return 0.0, 1.0
    p = k / n
    center = (p + z * z / (2 * n)) / (1 + z * z / n)
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return center - margin, center + margin


def scores(resolved_rows, gold_rows):
    """Par stratégie : exactitude (une abstention compte comme une erreur), précision sur les items
    décidés, couverture. Le tableau est trié par exactitude décroissante."""
    truth = {(g["entity_id"], g["property"]): g["true_value"] for g in gold_rows}
    if not truth:
        raise ValueError("jeu de référence vide")
    by_strategy = {}
    for r in resolved_rows:
        key = (r["entity_id"], r["property"])
        if key in truth:
            by_strategy.setdefault(r["strategy"], {})[key] = r["value"]
    table = []
    for name, chosen in by_strategy.items():
        correct = sum(truth[key] == value for key, value in chosen.items())
        low, high = wilson(correct, len(truth))
        table.append({"strategy": name, "accuracy": correct / len(truth), "ci_low": low, "ci_high": high,
                      "precision": correct / len(chosen), "coverage": len(chosen) / len(truth),
                      "correct": correct, "decided": len(chosen), "gold": len(truth)})
    return sorted(table, key=lambda t: (-t["accuracy"], t["strategy"]))


def markdown(table):
    lines = ["| Stratégie | Exactitude | IC 95 % | Précision (décidés) | Couverture |", "|---|---|---|---|---|"]
    lines += [f"| `{t['strategy']}` | {t['accuracy']:.0%} ({t['correct']}/{t['gold']}) | "
              f"[{t['ci_low']:.0%} ; {t['ci_high']:.0%}] | {t['precision']:.0%} | {t['coverage']:.0%} |"
              for t in table]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Évaluation de la résolution (T33-T34).")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("sheet", help="feuille d'annotation des contradictions")
    p.add_argument("claims", nargs="*", type=Path)
    p.add_argument("--films", type=Path, default=FILMS)
    p.add_argument("--size", type=int, default=None, help="défaut : toutes les contradictions")
    p.add_argument("--out", type=Path, default=SHEET)
    p = sub.add_parser("agree", help="accord entre deux annotateurs, jeu de référence")
    p.add_argument("sheet_a", type=Path)
    p.add_argument("sheet_b", type=Path)
    p.add_argument("--out", type=Path, default=GOLD)
    p = sub.add_parser("score", help="exactitude des stratégies")
    p.add_argument("--resolved", type=Path, default=resolve.OUT)
    p.add_argument("--gold", type=Path, default=GOLD)
    args = parser.parse_args(argv)

    if args.command == "sheet":
        files = args.claims or sorted(resolve.CLAIMS_DIR.glob("*.jsonl"))
        if not files:
            sys.exit(f"evaluate : aucun fichier d'affirmations dans {resolve.CLAIMS_DIR}")
        rows = annotation_sheet([c for path in files for c in read_jsonl(path)], read_csv(args.films), args.size)
        write_csv(rows, args.out, SHEET_FIELDS)
        print(f"evaluate : {len(rows)} contradictions à annoter -> {args.out}")
    elif args.command == "agree":
        result = agreement(read_csv(args.sheet_a), read_csv(args.sheet_b))
        write_csv(result["gold"], args.out, ["entity_id", "property", "true_value", "type"])
        kappa = "n/a" if result["type_kappa"] is None else f"{result['type_kappa']:.2f}"
        print(f"evaluate : {result['annotated']} items annotés par les deux, accord sur la valeur "
              f"{result['value_agreement']:.0%}, kappa sur le type {kappa}")
        print(f"jeu de référence : {len(result['gold'])} items -> {args.out}")
        for entity_id, prop, a, b in result["disagreements"]:
            print(f"  désaccord à discuter : {entity_id} {prop} : {a!r} contre {b!r}")
    else:
        print(markdown(scores(read_csv(args.resolved), read_csv(args.gold))))


if __name__ == "__main__":
    main()
