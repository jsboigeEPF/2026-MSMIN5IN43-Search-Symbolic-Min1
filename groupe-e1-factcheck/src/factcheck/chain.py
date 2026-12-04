"""Chaîne en plusieurs étapes : résolution d'entité, déclarations, croisement officiel.

1. contrôle des libellés des classes écrites de mémoire (data/classes.json) ;
2. résolution, en deux lots, de chaque entité par libellé exact, classe et département ;
   la désignation de chaque affirmation est écrite d'avance dans data/resolution.json ;
3. lecture des déclarations des entités résolues ; verdict par les règles de verify ;
4. croisement fédéré avec l'Insee RDF (communes seulement).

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
COMMUNE = "Q484170"
LOTS = 2
BAD_CLASS = "Invérifiable par notre requête : le libellé de la classe {} n'est pas celui attendu."
NO_DEPARTMENT_CROSSING = "absent : le croisement n'est pas réalisé pour les départements"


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
                 f"?item rdfs:label ?label .",
                 f"?item wdt:P31/wdt:P279* wd:{_qid(ref['classe'])} ."]
        if "departement" in ref:
            lines.append(f"?item wdt:P131+ ?dep . ?dep wdt:P31 wd:{DEPARTMENT} ; "
                         f"rdfs:label {_literal(ref['departement'])}@fr .")
        lines += ["FILTER NOT EXISTS { ?item wdt:P576 ?end . }",
                  "OPTIONAL { ?item wdt:P374 ?insee . }"]
        blocks.append("{\n    " + "\n    ".join(lines) + "\n  }")
    # L'optimiseur est désactivé pour évaluer le libellé (très sélectif) avant la classe.
    return ('SELECT DISTINCT ?key ?item ?insee WHERE {\n  hint:Query hint:optimizer "None" .\n  '
            + " UNION ".join(blocks) + "\n}")


def class_query(classes):
    values = " ".join(f"wd:{_qid(q)}" for q in sorted(classes))
    return f"""SELECT ?class ?label WHERE {{
  VALUES ?class {{ {values} }}
  ?class rdfs:label ?label .
  FILTER(LANG(?label) IN ("fr", "en", "mul"))
}}"""


def wrong_classes(rows, expected):
    """Classes dont aucun libellé lu ne figure parmi ceux attendus (ou sans libellé)."""
    seen = {}
    for row in rows:
        qid = row["class"]["value"].rsplit("/", 1)[-1]
        seen.setdefault(qid, set()).add(row["label"]["value"].casefold())
    return {qid for qid, labels in expected.items()
            if not seen.get(qid, set()) & {text.casefold() for text in labels}}


def _classes_of(spec):
    for ref in spec["roles"].values():
        yield ref["classe"]
        if "departement" in ref:
            yield DEPARTMENT


def coverage_query(code="69123"):
    """Années de population disponibles à l'Insee RDF pour une commune témoin."""
    return f"""PREFIX idemo: <http://rdf.insee.fr/def/demo#>
PREFIX igeo: <http://rdf.insee.fr/def/geo#>
SELECT ?year WHERE {{
  SERVICE <{INSEE_ENDPOINT}> {{
    ?commune igeo:codeCommune {_literal(code)}^^xsd:token ; idemo:population ?population .
    ?population idemo:date ?date .
    BIND(YEAR(?date) AS ?year)
  }}
}}"""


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


def _status(verdict, reason):
    return {"verdict": verdict, "valeur": None, "incertitudes": [reason], "croisement": None}


def _federate(specs, unique, found, client, steps):
    """Croisement fédéré des communes résolues ; renvoie {(code, année): valeur}."""
    pairs = {}
    for claim_id, items in unique.items():
        spec = specs[claim_id]
        ref = spec["roles"].get("principal")
        if ref and ref["classe"] == COMMUNE and spec.get("annee") and spec["propriete"] == "P1082":
            codes = found[f"{claim_id}/principal"][items["principal"]]
            if len(codes) == 1:
                pairs[claim_id] = (next(iter(codes)), spec["annee"])
    if not pairs:
        steps["federation"] = "non tentée"
        return pairs, {}
    try:
        steps["couverture"] = sorted({int(r["year"]["value"])
                                      for r in client.query(coverage_query())["rows"]})
    except SparqlError as exc:
        steps["couverture"] = f"inconnue : {exc}"
    steps["requete_federee"] = federation_query(pairs.values())
    try:
        steps["federation"], values = federation_values(
            client.query(steps["requete_federee"])["rows"])
    except SparqlError as exc:
        steps["federation"], values = "pas de fédération", {}
        steps["erreur_federation"] = str(exc)
    return pairs, values


def run_chain(specs, client, classes):
    """Renvoie (résultats, intermédiaires). ``classes`` : identifiant -> libellés attendus."""
    steps = {"classes": None, "resolutions": [], "declarations": None, "elements": {},
             "federation": "non tentée"}
    used = {q for spec in specs.values() for q in _classes_of(spec)}
    steps["classes"] = class_query(used)
    try:
        rows = client.query(steps["classes"])["rows"]
    except SparqlError as exc:
        return {k: _status("non_verifie", str(exc)) for k in specs}, steps
    bad = wrong_classes(rows, {q: classes.get(q, []) for q in used})
    steps["classes_fausses"] = sorted(bad)

    results, usable = {}, {}
    for claim_id, spec in specs.items():
        wrong = sorted(bad & set(_classes_of(spec)))
        if wrong:
            results[claim_id] = _status("inverifiable", BAD_CLASS.format(", ".join(wrong)))
        else:
            usable[claim_id] = spec

    found, ids, size = {}, list(usable), -(-len(usable) // LOTS)
    for start in range(0, len(ids), size or 1):
        lot = {k: usable[k] for k in ids[start:start + size]}
        query = resolution_query(lot)
        steps["resolutions"].append(query)
        try:
            found.update(resolved(client.query(query)["rows"]))
        except SparqlError as exc:
            results.update({k: _status("non_verifie", str(exc)) for k in lot})

    unique = {}
    for claim_id, spec in usable.items():
        if claim_id in results:
            continue
        items, problems = {}, []
        for role in spec["roles"]:
            candidates = sorted(found.get(f"{claim_id}/{role}", {}))
            steps["elements"][f"{claim_id}/{role}"] = candidates
            if len(candidates) == 1:
                items[role] = candidates[0]
            else:
                problems.append(f"{role} : {len(candidates)} élément(s) {', '.join(candidates)}".strip())
        if problems:
            results[claim_id] = _status("inverifiable",
                                        "Résolution non unique. " + " ; ".join(problems))
        else:
            unique[claim_id] = items
    if not unique:
        return results, steps

    pairs = {(item, specs[k]["propriete"]) for k, items in unique.items() for item in items.values()}
    steps["declarations"] = queries.entity_query(pairs)
    try:
        answer = client.query(steps["declarations"])
    except SparqlError as exc:
        results.update({k: _status("non_verifie", str(exc)) for k in unique})
        return results, steps

    crossed, official = _federate(specs, unique, found, client, steps)
    for claim_id, items in unique.items():
        spec = specs[claim_id]
        try:
            outcome = _judge(spec, items, answer["rows"], int(answer["fetched_at"][:4]))
        except LookupError as exc:
            outcome = _unverifiable(str(exc))
        outcome["croisement"] = None
        if crossed.get(claim_id) in official:
            wikidata = [float(r["norm" if "norm" in r else "raw"]["value"])
                        for r in answer["rows"]
                        if r.get("entity", {}).get("value", "").rsplit("/", 1)[-1] == items["principal"]
                        and r.get("date", {}).get("value", "").startswith(str(spec["annee"]))
                        and not r["rank"]["value"].endswith("DeprecatedRank")]
            outcome["croisement"] = crossing(spec, official[crossed[claim_id]],
                                             "Insee RDF (fédération)", outcome["verdict"],
                                             sorted(set(wikidata)))
        elif any(ref["classe"] == DEPARTMENT for ref in spec["roles"].values()):
            outcome["croisement"] = {"statut": NO_DEPARTMENT_CROSSING}
        results[claim_id] = outcome
    return results, steps
