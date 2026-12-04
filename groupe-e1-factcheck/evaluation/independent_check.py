"""Recalcule les verdicts à partir du cache, sans importer le pipeline.

Règles appliquées (les mêmes que celles annoncées, réécrites séparément) :
  rang    : ignorer « obsolète » ; « préféré » s'il existe (sauf valeur d'une année citée)
  partie  : écarter les valeurs partielles s'il en existe d'entières
  date    : garder la date la plus récente ; année citée absente => invérifiable
  ancien  : sans année, une valeur retenue datée de plus de 3 ans à la consultation ne peut
            pas infirmer (invérifiable) ; si elle est isolée, seulement pour population,
            visiteurs et effectif ; un écart d'au moins un facteur 2 reste infirmé
  valeur  : confirmé si écart <= tolérance (0,5 %), infirmé si > max(5 %, tolérance)
"""

import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
KM2 = "Q712226"


def tail(cell):
    return cell["value"].split("/")[-1].split("#")[-1]


def load_cache(folder=DATA / "cache"):
    """Renvoie (déclarations par (entité ou nom, propriété), communes, fleuves)."""
    facts, communes, rivers = {}, {}, {}
    for path in sorted(Path(folder).glob("*.json")):
        for r in json.loads(path.read_text(encoding="utf-8")).get("rows", []):
            if "prop" in r and "statement" in r:
                number, unit = (r["norm"], r["normUnit"]) if "norm" in r else (r["raw"], r["rawUnit"])
                scale = 1_000_000 if tail(unit) == KM2 else 1
                key = (r["name"]["value"] if "name" in r else tail(r["entity"]), tail(r["prop"]))
                fact = facts.setdefault(key, {}).setdefault(r["statement"]["value"], {
                    "v": float(number["value"]) * scale, "rank": tail(r["rank"]),
                    "date": "", "partial": False})
                fact["date"] = max(fact["date"], r.get("date", {}).get("value", "")[:10])
                fact["partial"] |= "part" in r
            elif "item" in r and "statement" in r:
                rivers.setdefault(tail(r["item"]), {})[r["statement"]["value"]] = (
                    float(r["value"]["value"]), tail(r["rank"]) == "PreferredRank")
            elif "item" in r and "value" in r:  # les lignes de résolution n'ont pas de valeur
                communes[tail(r["item"])] = float(r["value"]["value"])
    return {k: list(v.values()) for k, v in facts.items()}, communes, rivers


def pick(facts, ref, year=None):
    found = facts.get((ref.get("nom") or ref["entite"], ref["propriete"]), [])
    usable = [f for f in found if f["rank"] != "DeprecatedRank"]
    if year:
        usable = [f for f in usable if f["date"].startswith(str(year))]
    else:
        usable = [f for f in usable if f["rank"] == "PreferredRank"] or usable
    usable = [f for f in usable if not f["partial"]] or usable
    latest = max((f["date"] for f in usable), default="")
    return sorted({f["v"] for f in usable if not latest or f["date"] == latest})


def consulted_year(folder=DATA / "cache"):
    """Année de la plus ancienne réponse en cache contenant des déclarations d'entités."""
    years = []
    for path in Path(folder).glob("*.json"):
        entry = json.loads(path.read_text(encoding="utf-8"))
        if any("prop" in r for r in entry.get("rows", [])):
            years.append(int(entry["fetched_at"][:4]))
    return min(years)


def too_old(facts, ref, consulted):
    found = facts.get((ref.get("nom") or ref["entite"], ref["propriete"]), [])
    usable = [f for f in found if f["rank"] != "DeprecatedRank"]
    series = {f["date"] for f in usable if f["date"]}
    if len(series) < 2 and ref["propriete"] not in ("P1082", "P1174", "P1128"):
        return False
    kept = [f for f in usable if f["rank"] == "PreferredRank"] or usable
    kept = [f for f in kept if not f["partial"]] or kept
    newest = max((f["date"] for f in kept), default="")
    return bool(newest) and consulted - int(newest[:4]) > 3


def three_way(all_true, all_false):
    return "confirme" if all_true else "infirme" if all_false else "nuance"


def check(spec, facts, communes, rivers, consulted=None):
    kind = spec["type"]
    if kind == "sans_entite":
        return "inverifiable"
    if kind == "valeur":
        values = pick(facts, spec, spec.get("annee"))
        if not values:
            return "inverifiable"
        gaps = [abs(spec["valeur"] - v) / v for v in values]
        tolerance = spec.get("tolerance", 0.005)
        verdict = three_way(max(gaps) <= tolerance, min(gaps) > max(0.05, tolerance))
        old = consulted and not spec.get("annee") and too_old(facts, spec, consulted)
        huge = all(spec["valeur"] >= 2 * v or spec["valeur"] <= v / 2 for v in values)
        return "inverifiable" if old and verdict == "infirme" and not huge else verdict
    if kind == "classement":
        if spec["requete"] == "communes":
            table = {item: [v] for item, v in communes.items()}
            best = dict(communes)
        else:
            table = {item: [v for v, _ in s.values()] for item, s in rivers.items()}
            best = {item: max([v for v, p in s.values() if p] or table[item])
                    for item, s in rivers.items()}
        me = spec["entite"]
        if me not in best:
            return "inverifiable"
        order = sorted(best, key=best.get, reverse=True)
        position = order.index(me)
        contested = any(
            (max(table[other]) >= min(table[me])) if i > position else (min(table[other]) <= max(table[me]))
            for i, other in enumerate(order) if other != me)
        return "nuance" if contested else "confirme" if position + 1 == spec["position"] else "infirme"
    names = ("population", "superficie") if kind == "densite" else ("gauche", "droite")
    a, b = (pick(facts, spec[n]) for n in names)
    if not a or not b:
        return "inverifiable"
    if kind == "comparaison":
        return three_way(min(a) > max(b), max(a) <= min(b))
    if kind == "densite":
        d = [p / (s / 1_000_000) for p in a for s in b]
        return three_way(min(d) > spec["seuil"], max(d) <= spec["seuil"])
    if kind == "ecart":
        errors = [abs(x - y - spec["valeur"]) for x in a for y in b]
        return three_way(max(errors) <= spec["marge"], min(errors) > spec["marge"])
    raise ValueError(f"Type inconnu : {kind}")


def run():
    facts, communes, rivers = load_cache()
    claims = []
    for name in ("claims_test.json", "claims_real.json"):
        claims += json.loads((DATA / name).read_text(encoding="utf-8"))
    consulted = consulted_year()
    return {c["id"]: check(c["verification"], facts, communes, rivers, consulted) for c in claims}


if __name__ == "__main__":
    published = json.loads((DATA / "results.json").read_text(encoding="utf-8"))
    recomputed = run()
    differences = {k: (published[k]["verdict"], v) for k, v in recomputed.items()
                   if published[k]["verdict"] != v}
    print(f"{len(recomputed) - len(differences)}/{len(recomputed)} verdicts identiques")
    for key, (pipeline, independent) in differences.items():
        print(f"  {key} : pipeline={pipeline}, vérificateur={independent}")
    raise SystemExit(1 if differences else 0)
