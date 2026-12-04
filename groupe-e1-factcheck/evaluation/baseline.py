"""Baseline naïve : première valeur de meilleur rang, sans date ni périmètre.

Imite ce que ferait une requête « wdt: » simple suivie d'une comparaison à 1 % près.
Elle est simulée à partir du même cache : aucune requête supplémentaire.
"""

from independent_check import load_cache


def first(facts, ref):
    found = [f for f in facts.get((ref.get("nom") or ref["entite"], ref["propriete"]), [])
             if f["rank"] != "DeprecatedRank"]
    found = [f for f in found if f["rank"] == "PreferredRank"] or found
    return found[0]["v"] if found else None


def verdict(condition):
    return "confirme" if condition else "infirme"


def judge(spec, facts, communes, rivers):
    kind = spec["type"]
    if kind == "sans_entite":
        return "inverifiable"
    if kind == "classement":
        best = (communes if spec["requete"] == "communes" else
                {i: max([v for v, p in s.values() if p] or [v for v, _ in s.values()])
                 for i, s in rivers.items()})
        order = sorted(best, key=best.get, reverse=True)
        return verdict(order.index(spec["entite"]) + 1 == spec["position"])
    if kind == "valeur":
        value = first(facts, spec)
        return "inverifiable" if value is None else verdict(abs(spec["valeur"] - value) / value <= 0.01)
    names = ("population", "superficie") if kind == "densite" else ("gauche", "droite")
    a, b = (first(facts, spec[n]) for n in names)
    if a is None or b is None:
        return "inverifiable"
    if kind == "comparaison":
        return verdict(a > b)
    if kind == "densite":
        return verdict(a / (b / 1_000_000) > spec["seuil"])
    return verdict(abs(a - b - spec["valeur"]) <= spec["marge"])


def run():
    import json
    from independent_check import DATA
    facts, communes, rivers = load_cache()
    claims = []
    for name in ("claims_test.json", "claims_real.json"):
        claims += json.loads((DATA / name).read_text(encoding="utf-8"))
    return {c["id"]: judge(c["verification"], facts, communes, rivers) for c in claims}
