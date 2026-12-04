"""Affirmations portant sur une année : événement, création, naissance, mort."""

# clé : (propriétés Wikidata consultées, libellé affiché, mots-clés)
KINDS = {
    "debut": (("P580", "P585"), "année de début", r"\b(commencée?|débutée?|éclatée?)\b"),
    "fin": (("P582", "P585"), "année de fin", r"\b(terminée?|achevée?|pris fin|fini)\b"),
    "naissance": (("P569",), "année de naissance", r"\bnée?\b"),
    "mort": (("P570",), "année de la mort", r"\b(morte?|décédée?)\b"),
    # Deux propriétés distinctes, sans repli de l'une sur l'autre : un bâtiment peut
    # être construit une année et inauguré une autre.
    "creation": (("P571",), "année de création ou de construction",
                 r"\b(fondée?|créée?|construite?|bâtie?)\b"),
    "ouverture": (("P1619",), "année d'inauguration ou d'ouverture",
                  r"\b(inaugurée?|ouverte?|ouvrit|a ouvert)\b"),
    "evenement": (("P585", "P580", "P582"), "année de l'événement",
                  r"\b(eu lieu|s'est (?:déroulée?|tenue?|passée?)|date de)\b"),
}


def date_query(entity, kind):
    values = " ".join(f"(wd:{entity} p:{p} psv:{p})" for p in KINDS[kind][0])
    return f"""SELECT ?label ?prop ?rank ?time ?precision WHERE {{
  VALUES (?entity ?prop ?psv) {{ {values} }}
  OPTIONAL {{ ?entity rdfs:label ?label . FILTER(LANG(?label) IN ("fr", "mul")) }}
  OPTIONAL {{
    ?entity ?prop ?statement .
    ?statement wikibase:rank ?rank ;
               ?psv [ wikibase:timeValue ?time ; wikibase:timePrecision ?precision ] .
  }}
}}"""


def _years(rows):
    """Années par propriété : rang préféré s'il existe, obsolètes et dates vagues exclues."""
    found = {}
    for row in rows:
        # Précision Wikidata : 9 = année ; en dessous (décennie, siècle) on ne conclut pas.
        if "time" not in row or int(row["precision"]["value"]) < 9:
            continue
        rank = row["rank"]["value"].rsplit("#", 1)[-1]
        if rank == "DeprecatedRank":
            continue
        text = row["time"]["value"]
        year = int(text[:text.index("-", 1)])
        prop = row["prop"]["value"].rsplit("/", 1)[-1]
        found.setdefault(prop, {}).setdefault(rank == "PreferredRank", set()).add(year)
    return {prop: sorted(ranks.get(True) or ranks[False]) for prop, ranks in found.items()}


def judge_date(kind, label, claimed, rows):
    def result(verdict, value, notes):
        return {"verdict": verdict, "valeur": value, "incertitudes": notes}

    labels = {r["label"]["value"].casefold() for r in rows if "label" in r}
    if label.casefold() not in labels:
        return result("inverifiable", None, ["Libellé inattendu pour cette entité."])
    years = _years(rows)
    start, end, point = years.get("P580"), years.get("P582"), years.get("P585")

    if kind == "evenement" and start and end:
        low, high = min(start), max(end)
        shown = f"de {low} à {high}"
        notes = ["Événement qui a une durée : toute année de la période est acceptée."]
        return result("confirme" if low <= claimed <= high else "infirme", shown, notes)

    for prop in KINDS[kind][0]:
        values = years.get(prop)
        if not values:
            continue
        shown = " / ".join(map(str, values))
        notes = [f"Propriété consultée : {prop}."]
        if len(values) > 1:
            notes.append("Plusieurs dates concurrentes de même rang.")
        if kind == "evenement" and prop != "P585":
            # Une seule borne connue : on ne peut pas infirmer le milieu de la période.
            if claimed not in values:
                after = prop == "P580" and claimed > min(values)
                before = prop == "P582" and claimed < max(values)
                if after or before:
                    return result("inverifiable", shown,
                                  notes + ["Une seule borne de la période est connue."])
        verdict = ("confirme" if values == [claimed] else
                   "nuance" if claimed in values else "infirme")
        return result(verdict, shown, notes)
    return result("inverifiable", None, [f"Aucune date assez précise dans Wikidata "
                                    f"({', '.join(KINDS[kind][0])})."])
