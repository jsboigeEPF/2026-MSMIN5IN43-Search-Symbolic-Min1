"""Chaîne en plusieurs étapes : résolution d'entité, déclarations, croisement officiel.

1. une requête désigne chaque entité par libellé exact, classe et, au besoin, département ;
   la désignation de chaque affirmation est écrite d'avance dans data/resolution.json ;
2. une requête lit les déclarations des entités résolues ; verdict par les règles de verify ;
3. croisement avec une valeur officielle lue par script (requête fédérée ou fichier).

Zéro élément, ou plusieurs, pour une désignation : l'affirmation est invérifiable.
"""

import csv
import re

from factcheck import queries
from factcheck.client import SparqlError
from factcheck.tolerance import tolerance
from factcheck.verify import CONFIRM_GAP, NUANCE_GAP, judge_difference, judge_value

INSEE_ENDPOINT = "http://rdf.insee.fr/sparql"
DEPARTMENT = "Q6465"


def _literal(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _qid(value):
    if not re.fullmatch(r"Q[1-9]\d*", value):
        raise ValueError(f"Identifiant de classe invalide : {value!r}")
    return value


def roles(specs):
    """(affirmation/rôle, désignation) pour chaque entité à résoudre."""
    for claim_id, spec in specs.items():
        for role, ref in spec["roles"].items():
            yield f"{claim_id}/{role}", ref


def resolution_query(specs):
    blocks = []
    for key, ref in roles(specs):
        label = _literal(ref["libelle"])
        lines = [f"BIND({_literal(key)} AS ?key)",
                 f"VALUES ?label {{ {label}@fr {label}@mul }}",
                 f"?item rdfs:label ?label ; wdt:P31/wdt:P279* wd:{_qid(ref['classe'])} ."]
        if "departement" in ref:
            lines.append(f"?item wdt:P131+ ?dep . ?dep wdt:P31 wd:{DEPARTMENT} ; "
                         f"rdfs:label {_literal(ref['departement'])}@fr .")
        lines += ["FILTER NOT EXISTS { ?item wdt:P576 ?end . }",
                  "OPTIONAL { ?item wdt:P374 ?insee . }"]
        blocks.append("{\n    " + "\n    ".join(lines) + "\n  }")
    return "SELECT DISTINCT ?key ?item ?insee WHERE {\n  " + " UNION ".join(blocks) + "\n}"


def resolved(rows):
    """clé -> {élément: ensemble de codes INSEE}."""
    found = {}
    for row in rows:
        item = row["item"]["value"].rsplit("/", 1)[-1]
        codes = found.setdefault(row["key"]["value"], {}).setdefault(item, set())
        if "insee" in row:
            codes.add(row["insee"]["value"])
    return found


def federation_query(pairs):
    """Population municipale de l'Insee RDF pour des couples (code commune, année)."""
    values = " ".join(f'({_literal(code)}^^xsd:token {int(year)})' for code, year in sorted(set(pairs)))
    return f"""PREFIX idemo: <http://rdf.insee.fr/def/demo#>
PREFIX igeo: <http://rdf.insee.fr/def/geo#>
SELECT ?code ?year ?value WHERE {{
  SERVICE <{INSEE_ENDPOINT}> {{
    VALUES (?code ?year) {{ {values} }}
    ?commune igeo:codeCommune ?code ; idemo:population ?population .
    ?population idemo:date ?date ; idemo:populationMunicipale ?value .
    FILTER(YEAR(?date) = ?year)
  }}
}}"""


def federation_values(rows):
    """Valeurs fédérées ; un résultat vide ne compte pas comme une fédération."""
    values = {(r["code"]["value"], int(r["year"]["value"])): float(r["value"]["value"]) for r in rows}
    return ("fédération" if values else "pas de fédération"), values


def read_official(path, code_column, value_column, delimiter=";", encoding="utf-8-sig"):
    """code -> valeur, lu dans un fichier officiel téléchargé (non commité)."""
    values = {}
    with open(path, newline="", encoding=encoding) as handle:
        for row in csv.DictReader(handle, delimiter=delimiter):
            code = row[code_column].strip()
            text = re.sub(r"\s", "", row[value_column]).replace(",", ".")
            if not code or not text:
                continue
            if code in values:
                raise ValueError(f"Code en double dans le fichier : {code}")
            values[code] = float(text)
    return values


def claim_tolerance(spec):
    """Tolérance calculée depuis le texte écrit ; sinon celle déjà fixée (A1 à A10)."""
    if "ecrit" in spec:
        return tolerance(spec["ecrit"], spec.get("approximatif", False))
    return spec.get("tolerance", CONFIRM_GAP)


def crossing(spec, value, source, wikidata_verdict, wikidata_values):
    """Même règle de seuils appliquée à la valeur officielle."""
    gap = abs(spec["valeur"] - value) / value
    limit = claim_tolerance(spec)
    verdict = ("confirme" if gap <= limit else
               "infirme" if gap > max(NUANCE_GAP, limit) else "nuance")
    return {"source": source, "valeur": value, "verdict": verdict,
            "accord": verdict == wikidata_verdict,
            "ecarts_wikidata": [(v - value) / value for v in wikidata_values]}


def _unverifiable(reason):
    return {"verdict": "inverifiable", "valeur": None, "incertitudes": [reason]}


def _refs(spec, items):
    return {role: {"entite": items[role], "libelle": ref["libelle"],
                   "propriete": spec["propriete"], "unite": spec["unite"]}
            for role, ref in spec["roles"].items()}


def _judge(spec, items, rows, consulted):
    refs = _refs(spec, items)
    if spec.get("type") == "ecart":
        return judge_difference({**spec, **refs}, rows)
    base = {k: v for k, v in spec.items() if k not in ("roles", "type", "tolerance")}
    return judge_value({**base, **refs["principal"], "tolerance": claim_tolerance(spec),
                        "consulte_en": consulted}, rows)


def run_chain(specs, client, official=None):
    """Renvoie (résultats, intermédiaires). ``official`` : code INSEE, année -> (valeur, source)."""
    official = official or {}
    steps = {"resolution": resolution_query(specs), "declarations": None, "elements": {}}

    def failed(reason):
        return ({k: {"verdict": "non_verifie", "valeur": None, "incertitudes": [reason],
                     "croisement": None} for k in specs}, steps)

    try:
        found = resolved(client.query(steps["resolution"])["rows"])
    except SparqlError as exc:
        return failed(str(exc))
    steps["elements"] = {key: sorted(found.get(key, {})) for key, _ in roles(specs)}

    unique, results = {}, {}
    for claim_id, spec in specs.items():
        items, problems = {}, []
        for role in spec["roles"]:
            candidates = steps["elements"][f"{claim_id}/{role}"]
            if len(candidates) == 1:
                items[role] = candidates[0]
            else:
                problems.append(f"{role} : {len(candidates)} élément(s) {', '.join(candidates)}".strip())
        if problems:
            results[claim_id] = {**_unverifiable("Résolution non unique. " + " ; ".join(problems)),
                                 "croisement": None}
        else:
            unique[claim_id] = items
    if not unique:
        return results, steps

    pairs = {(item, specs[k]["propriete"]) for k, items in unique.items() for item in items.values()}
    steps["declarations"] = queries.entity_query(pairs)
    try:
        answer = client.query(steps["declarations"])
    except SparqlError as exc:
        return failed(str(exc))

    for claim_id, items in unique.items():
        spec = specs[claim_id]
        try:
            outcome = _judge(spec, items, answer["rows"], int(answer["fetched_at"][:4]))
        except LookupError as exc:
            outcome = _unverifiable(str(exc))
        outcome["croisement"] = None
        if "principal" in items and spec.get("annee"):
            codes = found[f"{claim_id}/principal"][items["principal"]]
            key = (next(iter(codes)), spec["annee"]) if len(codes) == 1 else None
            if key in official:
                value, source = official[key]
                wikidata = [float(r["norm" if "norm" in r else "raw"]["value"])
                            for r in answer["rows"]
                            if r.get("entity", {}).get("value", "").rsplit("/", 1)[-1] == items["principal"]
                            and r.get("date", {}).get("value", "").startswith(str(spec["annee"]))
                            and not r["rank"]["value"].endswith("DeprecatedRank")]
                outcome["croisement"] = crossing(spec, value, source, outcome["verdict"],
                                                 sorted(set(wikidata)))
        results[claim_id] = outcome
    return results, steps
