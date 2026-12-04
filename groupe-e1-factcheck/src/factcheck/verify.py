"""Produit un verdict pour chaque affirmation.

Usage :
    PYTHONPATH=src python -m factcheck.verify            # hors ligne (cache)
    PYTHONPATH=src python -m factcheck.verify --online   # autorise le réseau
"""

import argparse
import json

from factcheck import queries
from factcheck.client import SparqlClient, SparqlError
from factcheck.export_web import ROOT, export

CONFIRM_GAP = 0.005  # écart relatif jusqu'auquel une valeur est confirmée (par défaut)
NUANCE_GAP = 0.05    # au-delà, elle est infirmée
# Sans année citée, une valeur datée de plus de 3 ans (par rapport à la consultation) ne
# permet pas d'infirmer : pour toute grandeur si elle vient d'une série, et seulement pour les
# grandeurs volatiles si elle est isolée. 3 ans : décalage de publication des populations
# légales de l'Insee (justification non vérifiée sur une source).
MAX_AGE = 3
VOLATILE = {"P1082", "P1174", "P1128"}  # population, visiteurs, effectif
# Exception : un écart d'au moins un facteur 2 reste infirmé. Choix du groupe : une évolution
# de quelques années explique rarement un doublement d'une population, alors qu'une erreur
# d'ordre de grandeur ou de périmètre le produit. Ce n'est pas vrai de toute grandeur
# (fréquentation en 2020-2021, effectif après une fusion).
HUGE_RATIO = 2
# Conversions appliquées quand Wikidata ne fournit pas de valeur normalisée.
CONVERSIONS = {"Q712226": ("Q25343", 1e6)}  # km² -> m²


def _short(uri):
    return uri.rsplit("/", 1)[-1].rsplit("#", 1)[-1]


def _result(verdict, value, notes):
    return {"verdict": verdict, "valeur": value, "incertitudes": notes}


def _unverifiable(reason):
    return _result("inverifiable", None, [reason])


def _number(value):
    """Format français : milliers séparés par une espace, virgule décimale."""
    return f"{value:,.2f}".rstrip("0").rstrip(".").replace(",", " ").replace(".", ",")


def _percent(ratio, trim=False):
    text = f"{ratio * 100:.2f}"
    if trim:  # « 3 % », « 0,5 % », « 0,01 % » : jamais arrondi à « 0 % »
        text = text.rstrip("0").rstrip(".")
    return text.replace(".", ",") + " %"


# --- Valeurs d'entités -------------------------------------------------------

def statements_of(rows, ref):
    """Déclarations d'une entité pour une propriété, après contrôle du libellé."""
    def matches(r):
        if "entity" not in r or _short(r["prop"]["value"]) != ref["propriete"]:
            return False
        if "nom" in ref:
            return r.get("name", {}).get("value") == ref["nom"]
        return _short(r["entity"]["value"]) == ref["entite"]

    mine = [r for r in rows if matches(r)]
    if "nom" in ref:
        found_ids = sorted({_short(r["entity"]["value"]) for r in mine})
        if len(found_ids) != 1:
            raise LookupError(f"« {ref['nom']} » : {len(found_ids)} entité(s) avec cette "
                              f"propriété {', '.join(found_ids)}.".replace(" .", "."))
    labels = {r["label"]["value"] for r in mine if "label" in r}
    if ref["libelle"].casefold() not in {label.casefold() for label in labels}:
        raise LookupError(f"Libellé inattendu pour {ref['entite']} : "
                          f"{', '.join(sorted(labels)) or 'aucun'}.")
    found = {}
    for r in mine:
        if "statement" not in r:
            continue
        key = "norm" if "norm" in r else "raw"
        unit = _short(r[key + "Unit"]["value"])
        unit, factor = CONVERSIONS.get(unit, (unit, 1))
        item = found.setdefault(r["statement"]["value"], {
            "rank": _short(r["rank"]["value"]),
            "amount": float(r[key]["value"]) * factor,
            "unit": unit,
            "date": None, "parts": {}})
        if "date" in r:
            item["date"] = max(item["date"] or "", r["date"]["value"][:10])
        if "part" in r:
            part = _short(r["part"]["value"])
            name = r.get("partLabel", {}).get("value")
            item["parts"][part] = name or item["parts"].get(part) or part
    return list(found.values())


def select(statements, year=None):
    """Choisit les déclarations de référence et décrit ce qui a été écarté."""
    kept = [s for s in statements if s["rank"] != "DeprecatedRank"]
    notes = []
    if year:
        # Valeur historique : le rang « préféré » désigne l'actuel, on l'ignore.
        kept = [s for s in kept if s["date"] and s["date"].startswith(str(year))]
    else:
        preferred = [s for s in kept if s["rank"] == "PreferredRank"]
        kept = preferred or kept
    whole = [s for s in kept if not s["parts"]]
    kept = whole or kept
    dates = [s["date"] for s in kept if s["date"]]
    if dates:
        if len(dates) < len(kept):
            notes.append("Des déclarations non datées ont été écartées au profit des datées.")
        kept = [s for s in kept if s["date"] == max(dates)]
        notes.append(f"Valeur datée du {max(dates)}.")
    elif kept:
        notes.append("La valeur retenue n'est pas datée dans Wikidata.")
    parts = sorted({f"{name} ({part})" for s in kept for part, name in s["parts"].items()})
    if parts:
        notes.append("Périmètre à vérifier : la valeur retenue s'applique à la partie "
                     f"« {', '.join(parts)} ».")
    if kept and len(statements) > len(kept):
        notes.append(f"{len(statements)} déclarations dans Wikidata, {len(kept)} retenue(s).")
    return kept, notes


def reference_values(rows, ref, year=None):
    """Valeurs retenues (unité contrôlée), notes, et toutes les déclarations valides."""
    statements = statements_of(rows, ref)
    kept, notes = select(statements, year)
    if not kept:
        when = f" pour l'année {year}" if year else ""
        raise LookupError(f"Aucune valeur exploitable pour {ref['libelle']}{when}.")
    if {s["unit"] for s in kept} != {ref["unite"]}:
        raise LookupError(f"Unité différente de celle attendue pour {ref['libelle']}.")
    values = sorted({s["amount"] for s in kept})
    if len(values) > 1:
        notes.append(f"Plusieurs valeurs concurrentes pour {ref['libelle']}.")
    others = [s["amount"] for s in statements
              if s["rank"] != "DeprecatedRank" and s["unit"] == ref["unite"]]
    return values, notes, others


def other_period(spec, rows):
    """Aucune valeur pour l'année citée : on montre l'autre, sans conclure."""
    values, notes, _ = reference_values(rows, spec)
    shown = f"{' / '.join(map(_number, values))} {spec['symbole']}".strip()
    return _result("inverifiable", f"{shown} (autre période)",
                   [f"Wikidata n'a aucune valeur pour {spec['annee']} : "
                    "la valeur affichée ne permet ni de confirmer ni d'infirmer."] + notes)


def stale_year(spec, rows):
    """Année de la valeur retenue si elle est devenue ancienne, sinon None."""
    statements = statements_of(rows, spec)
    series = {s["date"] for s in statements if s["date"] and s["rank"] != "DeprecatedRank"}
    kept, _ = select(statements)
    newest = max((s["date"] for s in kept if s["date"]), default=None)
    consulted = spec.get("consulte_en")
    if not newest or not consulted or (len(series) < 2 and spec["propriete"] not in VOLATILE):
        return None
    return int(newest[:4]) if consulted - int(newest[:4]) > MAX_AGE else None


def judge_value(spec, rows):
    year = spec.get("annee")
    if year and not any(s["date"] and s["date"].startswith(str(year))
                        and s["rank"] != "DeprecatedRank" for s in statements_of(rows, spec)):
        return other_period(spec, rows)
    values, notes, _ = reference_values(rows, spec, year)
    claimed = spec["valeur"]
    tolerance = spec.get("tolerance", CONFIRM_GAP)
    gaps = [abs(claimed - v) / abs(v) if v else float("inf") for v in values]
    if max(gaps) <= tolerance:
        verdict = "confirme"
    elif min(gaps) > max(NUANCE_GAP, tolerance):
        verdict = "infirme"
    else:
        verdict = "nuance"
    if all(v > 0 and (claimed / v >= 10 or claimed / v <= 0.1) for v in values):
        notes.append("Écart d'au moins un facteur 10 : valeur aberrante ou erreur d'unité probable.")
    notes.append(f"Écart relatif minimal : {_percent(min(gaps))} "
                 f"(tolérance : {_percent(tolerance, trim=True)}).")
    shown = f"{' / '.join(map(_number, values))} {spec['symbole']}".strip()
    old = None if year else stale_year(spec, rows)
    if old:
        shown += f" (valeur de {old})"
        notes.insert(0, f"ATTENTION : la valeur la plus récente retenue date de {old}, plus de "
                        f"{MAX_AGE} ans avant la consultation ; elle ne décrit pas forcément "
                        "la situation actuelle.")
        huge = all(v > 0 and (claimed / v >= HUGE_RATIO or claimed / v <= 1 / HUGE_RATIO)
                   for v in values)
        if verdict == "infirme" and not huge:
            verdict = "inverifiable"
    return _result(verdict, shown, notes)


def judge_comparison(spec, rows):
    """« gauche est plus grand que droite »."""
    left, right = spec["gauche"], spec["droite"]
    a, notes_a, all_a = reference_values(rows, left)
    b, notes_b, all_b = reference_values(rows, right)
    if min(a) > max(b):
        verdict = "confirme"
    elif max(a) <= min(b):
        verdict = "infirme"
    else:
        verdict = "nuance"
    notes = [f"{left['libelle']} — {n}" for n in notes_a]
    notes += [f"{right['libelle']} — {n}" for n in notes_b]
    notes.append("Sans qualificateur, Wikidata ne précise pas le périmètre des valeurs "
                 "(métropole, outre-mer, eaux…).")
    if verdict == "confirme" and min(all_a) <= max(all_b):
        notes.append("La conclusion s'inverse avec certaines valeurs non retenues (périmètre).")
    shown = " ; ".join(
        f"{ref['libelle']} : {' / '.join(_number(v * spec['facteur']) for v in values)} {spec['symbole']}"
        for ref, values in ((left, a), (right, b)))
    return _result(verdict, shown, notes)


def judge_difference(spec, rows):
    """« gauche dépasse droite de N » : on compare l'écart calculé à l'écart annoncé."""
    left, right = spec["gauche"], spec["droite"]
    a, notes_a, _ = reference_values(rows, left)
    b, notes_b, _ = reference_values(rows, right)
    differences = [x - y for x in a for y in b]
    gaps = [abs(d - spec["valeur"]) for d in differences]
    if max(gaps) <= spec["marge"]:
        verdict = "confirme"
    elif min(gaps) <= spec["marge"]:
        verdict = "nuance"
    else:
        verdict = "infirme"
    notes = [f"{left['libelle']} — {n}" for n in notes_a]
    notes += [f"{right['libelle']} — {n}" for n in notes_b]
    if verdict == "infirme" and min(differences) > 0:
        notes.append("Le dépassement lui-même est exact ; c'est l'écart annoncé qui ne l'est pas.")
    shown = " ; ".join(f"{ref['libelle']} : {' / '.join(map(_number, v))} {spec['symbole']}"
                       for ref, v in ((left, a), (right, b)))
    difference = " / ".join(_number(round(d, 2)) for d in differences)
    return _result(verdict, f"{shown} ; écart : {difference} {spec['symbole']}", notes)


def judge_density(spec, rows):
    """Population divisée par la superficie (m² convertis en km²), comparée à un seuil."""
    population, notes_p, _ = reference_values(rows, spec["population"])
    area, notes_a, _ = reference_values(rows, spec["superficie"])
    densities = [p / (a / 1e6) for p in population for a in area]
    threshold = spec["seuil"]
    if min(densities) > threshold:
        verdict = "confirme"
    elif max(densities) <= threshold:
        verdict = "infirme"
    else:
        verdict = "nuance"
    notes = [f"Population — {n}" for n in notes_p] + [f"Superficie — {n}" for n in notes_a]
    notes.append("Densité calculée à partir de deux déclarations qui peuvent différer de date.")
    if min(abs(d - threshold) / threshold for d in densities) <= NUANCE_GAP:
        notes.append("Résultat à moins de 5 % du seuil : sensible au choix des valeurs.")
    return _result(verdict, f"{' / '.join(_number(round(d, 1)) for d in densities)} hab./km²", notes)


# --- Classements -------------------------------------------------------------

def ranking(rows):
    """Meilleure valeur par élément (rang préféré s'il existe), triée."""
    items = {}
    for r in rows:
        qid = _short(r["item"]["value"])
        item = items.setdefault(qid, {"id": qid, "label": qid, "values": {}, "all": set()})
        if "label" in r:
            item["label"] = r["label"]["value"]
        value = float(r["value"]["value"])
        preferred = _short(r.get("rank", {}).get("value", "")) == "PreferredRank"
        item["values"][value] = item["values"].get(value, False) or preferred
        item["all"].add(value)
    for item in items.values():
        chosen = [v for v, preferred in item["values"].items() if preferred] or list(item["values"])
        item["best"] = max(chosen)
    return sorted(items.values(), key=lambda i: -i["best"])


def judge_ranking(spec, rows):
    ordered = ranking(rows)
    position = next((n for n, item in enumerate(ordered, 1) if item["id"] == spec["entite"]), None)
    if position is None:
        return _unverifiable(f"{spec['libelle']} est absent des résultats : périmètre à revoir.")
    scale, symbol = spec["facteur"], spec["symbole"]
    top = " ; ".join(f"{n}. {i['label']} ({_number(round(i['best'] * scale))} {symbol})"
                     for n, i in enumerate(ordered[:3], 1))
    notes = [spec["perimetre"], "Les valeurs comparées peuvent dater d'années différentes."]
    if "reserve" in spec:
        notes.insert(0, spec["reserve"])
    expected = spec["position"]
    verdict = "confirme" if position == expected else "infirme"
    mine = ordered[position - 1]
    rivals = [i for i in ordered if i is not mine]
    # Un rival dont une des valeurs franchit la nôtre rend le classement contestable.
    flips = [i for n, i in enumerate(ordered, 1) if n != position and (
        (n > position and max(i["all"]) >= min(mine["all"])) or
        (n < position and min(i["all"]) <= max(mine["all"])))]
    if flips and rivals:
        notes.append("Classement sensible à la valeur retenue face à : "
                     f"{', '.join(i['label'] for i in flips)}.")
        verdict = "nuance"
    for item in ordered[:max(position, 2)]:
        if len(item["all"]) > 1:
            values = ", ".join(_number(round(v * scale)) for v in sorted(item["all"]))
            notes.append(f"{item['label']} : plusieurs valeurs ({values} {symbol}).")
    notes.append(f"Position trouvée pour {spec['libelle']} : {position}.")
    return _result(verdict, top, notes)


# --- Orchestration -----------------------------------------------------------

JUDGES = {"valeur": judge_value, "comparaison": judge_comparison, "ecart": judge_difference,
          "densite": judge_density, "classement": judge_ranking}
RANKING_QUERIES = {"communes": queries.COMMUNES, "fleuves": queries.RIVERS}


def entity_pairs(claims, key="entite"):
    for claim in claims:
        spec = claim.get("verification", {})
        refs = [spec] + [spec[k] for k in ("gauche", "droite", "population", "superficie") if k in spec]
        for ref in refs:
            if "propriete" in ref and key in ref:
                yield ref[key], ref["propriete"]


def verify_all(claims, client):
    pairs = list(entity_pairs(claims))
    shared = queries.entity_query(pairs) if pairs else None
    names = list(entity_pairs(claims, "nom"))
    by_name = queries.named_query(names) if names else None
    results, answers = {}, {}
    for claim in claims:
        spec = claim.get("verification")
        if not spec:
            continue
        if spec["type"] == "sans_entite":
            results[claim["id"]] = {**_unverifiable(spec["raison"]), "requete": None,
                                    "consulte_le": None}
            continue
        refs = [spec] + [v for v in spec.values() if isinstance(v, dict)]
        if spec["type"] == "classement":
            query = RANKING_QUERIES[spec["requete"]]
            needed = [query]
        else:
            needed = [q for q, key in ((shared, "entite"), (by_name, "nom"))
                      if any(key in ref for ref in refs)]
        for query in needed:
            if query not in answers:
                try:
                    answers[query] = client.query(query)
                except SparqlError as exc:
                    answers[query] = exc  # une requête en échec n'est pas retentée
        text = "\n\n".join(needed)
        failures = [str(answers[q]) for q in needed if isinstance(answers[q], SparqlError)]
        if failures:
            # Une panne n'est pas un verdict : l'affirmation reste non vérifiée.
            results[claim["id"]] = {**_result("non_verifie", None, failures),
                                    "requete": text, "consulte_le": None}
            continue
        consulted = min(answers[q]["fetched_at"] for q in needed)[:10]
        try:
            outcome = JUDGES[spec["type"]]({**spec, "consulte_en": int(consulted[:4])},
                                           [r for q in needed for r in answers[q]["rows"]])
        except LookupError as exc:
            outcome = _unverifiable(str(exc))
        results[claim["id"]] = {**outcome, "requete": text, "consulte_le": consulted}
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", help="autorise les requêtes réseau")
    args = parser.parse_args()
    client = SparqlClient(online=args.online)
    results = {}
    # Un lot par fichier : ajouter une affirmation réelle n'invalide pas le cache des tests.
    for name in ("claims_test.json", "claims_real.json"):
        claims = json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))
        results.update(verify_all(claims, client))
    for key, result in results.items():
        print(key, result["verdict"], "|", result["valeur"])
        for note in result["incertitudes"]:
            print("     -", note)
    (ROOT / "data" / "results.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    export()


if __name__ == "__main__":
    main()
