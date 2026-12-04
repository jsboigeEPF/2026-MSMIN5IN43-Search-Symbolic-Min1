"""Contenu de révisions choisies : déclarations de longueur (rang, qualificatifs, références).

Usage : PYTHONPATH=src python -m factcheck.revisions            # hors ligne (cache)

Seuls l'identifiant, la révision parente, la date et les déclarations de la propriété sont
conservés. Aucun nom de contributeur ni résumé n'est demandé.
"""

import json

from factcheck.client import ServiceUnavailable
from factcheck.history import API, PROPERTY


def _value(snak):
    """Valeur d'un « snak » réduite à une chaîne."""
    data = snak.get("datavalue", {}).get("value")
    if data is None:
        return snak.get("snaktype", "inconnu")
    if isinstance(data, dict):
        for key in ("amount", "id", "time", "text"):
            if key in data:
                return str(data[key]).lstrip("+")
        return str(data.get("numeric-id", ""))
    return str(data)


def _snaks(groups):
    return {prop: [_value(s) for s in snaks] for prop, snaks in (groups or {}).items()}


def statements(content, prop=PROPERTY):
    claims = json.loads(content).get("claims") or {}
    return [{"id": c["id"].lower(), "valeur": _value(c["mainsnak"]),
             "unite": str((c["mainsnak"].get("datavalue", {}).get("value") or {})
                          .get("unit", "")).rsplit("/", 1)[-1],
             "rang": c.get("rank", "normal"), "qualificatifs": _snaks(c.get("qualifiers")),
             "references": [_snaks(r.get("snaks")) for r in c.get("references", [])]}
            for c in (claims.get(prop, []) if isinstance(claims, dict) else [])]


def extract(payload):
    """Réponse de l'API réduite ; une réponse incomplète est une erreur, jamais mise en cache."""
    if "continue" in payload:
        raise ServiceUnavailable("Réponse incomplète : demander moins de révisions.")
    found = {}
    for page in payload["query"].get("pages", []):
        for revision in page.get("revisions", []):
            main = revision.get("slots", {}).get("main", {})
            if "content" not in main:
                raise ServiceUnavailable(f"Contenu absent pour la révision {revision['revid']}.")
            found[str(revision["revid"])] = {
                "element": page["title"], "parent": revision.get("parentid"),
                "date": revision["timestamp"], "declarations": statements(main["content"])}
    if not found:
        raise ServiceUnavailable("Aucune révision dans la réponse.")
    return found


def parameters(revids):
    return {"action": "query", "prop": "revisions", "revids": "|".join(map(str, sorted(revids))),
            "rvprop": "ids|timestamp|content", "rvslots": "main", "format": "json",
            "formatversion": "2", "maxlag": "5"}


def fetch(client, revids):
    return client.get_json(API, parameters(revids), extract)


def changes(revisions):
    """Différences entre chaque révision et sa parente, quand les deux sont connues."""
    found = []
    for revid, after in sorted(revisions.items(), key=lambda i: int(i[0])):
        before = revisions.get(str(after["parent"]))
        if not before:
            continue
        old = {s["id"]: s for s in before["declarations"]}
        new = {s["id"]: s for s in after["declarations"]}
        for key in sorted(old.keys() | new.keys()):
            a, b = old.get(key), new.get(key)
            if a == b:
                continue
            kinds = (["création"] if not a else ["suppression"] if not b else
                     [name for name, field in (("valeur", "valeur"), ("rang", "rang"),
                                               ("qualificatifs", "qualificatifs"),
                                               ("références", "references"), ("unité", "unite"))
                      if a[field] != b[field]])
            found.append({"revid": int(revid), "date": after["date"][:10],
                          "element": after["element"], "declaration": key, "changement": kinds,
                          "avant": a, "apres": b})
    return found


def rank_history(revisions):
    """Pour chaque déclaration, les passages d'un rang à un autre entre deux états observés.

    « exact » : observé entre une révision et sa parente ; sinon seul l'intervalle est connu.
    """
    found, last = [], {}
    for revid, state in sorted(revisions.items(), key=lambda i: int(i[0])):
        for s in state["declarations"]:
            key = (state["element"], s["id"])
            previous = last.get(key)
            if previous and previous["rang"] != s["rang"]:
                found.append({"element": state["element"], "declaration": s["id"],
                              "valeur": s["valeur"], "de": previous["rang"], "vers": s["rang"],
                              "apres_le": previous["date"], "au_plus_tard": state["date"],
                              "revid": int(revid),
                              "exact": str(state["parent"]) == previous["revid"]})
            last[key] = {"rang": s["rang"], "date": state["date"], "revid": revid}
    return found
