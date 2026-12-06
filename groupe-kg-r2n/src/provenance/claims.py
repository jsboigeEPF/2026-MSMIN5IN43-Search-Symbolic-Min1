"""Contrat C1 : format commun des affirmations. Spécification complète : CONTRATS.md.

Modifier ce fichier, c'est changer le contrat : PR approuvée par les trois membres.

Une affirmation est un dict à 7 clés, une ligne JSON par affirmation :
    {"entity_id": "tt6751668", "property": "runtime", "value": "132",
     "source": "omdb", "as_of": "2026-12-07T10:00:00Z",
     "method": "structured_field", "source_revision": null}
"""
import json
import re
import unicodedata
from datetime import datetime, timezone

EX = "http://example.org/"
FILM = "https://www.imdb.com/title/"  # un film = son IRI IMDb : la clé d'alignement
PROV = "http://www.w3.org/ns/prov#"

# propriété -> (fonctionnelle ?, type de la valeur)
PROPERTIES = {
    "runtime": (True, "xsd:integer"),  # minutes
    "releaseYear": (True, "xsd:gYear"),  # année de la première sortie publique
    "oscarsWon": (True, "xsd:integer"),
    "director": (False, "iri"),  # person(nom)
    "award": (False, "iri"),  # une valeur de AWARDS
}

AWARDS = {EX + "OscarBestPicture"}

# Propriétaire : lot B (Rémi). Figées le 6 décembre avec la règle C4, avant l'annotation du jeu de référence.
SOURCES = {  # nom -> (IRI, fiabilité a priori)
    "wikidata": (EX + "Wikidata", 0.9),
    "wikipedia": (EX + "Wikipedia", 0.85),
    "omdb": (EX + "OMDb", 0.8),
    "dbpedia": (EX + "DBpedia", 0.8),
}
METHODS = {  # méthode d'extraction -> qualité
    "structured_field": 1.0,
    "infobox_field": 0.9,
    "table_parsing": 0.8,
    "free_text_regex": 0.6,
}

FIELDS = ("entity_id", "property", "value", "source", "as_of", "method", "source_revision")
AS_OF_FORMAT = "%Y-%m-%dT%H:%M:%SZ"


def utc_now():
    return datetime.now(timezone.utc).strftime(AS_OF_FORMAT)


def film(entity_id):
    return FILM + entity_id


def person(name):
    """IRI d'une personne. "Bong Joon-ho" et "Bong Joon Ho" donnent la même IRI."""
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return EX + "person_" + "_".join(re.findall(r"[a-z0-9]+", ascii_name))


def validate(c):
    """Lève ValueError si l'affirmation ne respecte pas le contrat."""
    if not isinstance(c, dict) or set(c) != set(FIELDS):
        raise ValueError(f"clés attendues {FIELDS} : {c!r}")
    if not re.fullmatch(r"tt\d{7,9}", str(c["entity_id"])):
        raise ValueError(f"entity_id doit être un identifiant IMDb : {c!r}")
    if c["property"] not in PROPERTIES:
        raise ValueError(f"propriété inconnue : {c!r}")
    if c["source"] not in SOURCES:
        raise ValueError(f"source inconnue : {c!r}")
    if c["method"] not in METHODS:
        raise ValueError(f"méthode inconnue : {c!r}")
    if c["source_revision"] is not None and not isinstance(c["source_revision"], str):
        raise ValueError(f"source_revision doit être une chaîne ou null : {c!r}")
    try:
        datetime.strptime(c["as_of"], AS_OF_FORMAT)
    except (TypeError, ValueError):
        raise ValueError(f"as_of doit être au format 2026-12-07T10:00:00Z : {c!r}") from None
    v, kind = c["value"], PROPERTIES[c["property"]][1]
    ok = isinstance(v, str) and {
        "xsd:integer": lambda: re.fullmatch(r"\d+", v),
        "xsd:gYear": lambda: re.fullmatch(r"\d{4}", v),
        "iri": lambda: v in AWARDS if c["property"] == "award"
        else re.fullmatch(re.escape(EX) + r"person_[a-z0-9_]+", v),
    }[kind]()
    if not ok:
        raise ValueError(f"valeur invalide pour {c['property']} ({kind}) : {c!r}")


def claim(entity_id, prop, value, source, method, as_of, source_revision=None):
    """Construit et valide une affirmation. À utiliser dans les moissonneurs."""
    c = {"entity_id": entity_id, "property": prop, "value": str(value), "source": source,
         "as_of": as_of, "method": method, "source_revision": source_revision}
    validate(c)
    return c


def confidence(c):
    """Confiance d'une affirmation = fiabilité de la source x qualité de l'extraction."""
    return round(SOURCES[c["source"]][1] * METHODS[c["method"]], 3)


def claim_iri(c):
    """IRI déterministe et lisible : même affirmation -> même IRI, chez tout le monde."""
    value = c["value"][len(EX):] if c["value"].startswith(EX) else c["value"]
    as_of = c["as_of"].replace("-", "").replace(":", "")
    return EX + "_".join(["claim", c["source"], c["entity_id"], c["property"], value, as_of])


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        claims = [json.loads(line) for line in f if line.strip()]
    for c in claims:
        validate(c)
    return claims


def write_jsonl(claims, path):
    with open(path, "w", encoding="utf-8") as f:
        for c in claims:
            validate(c)
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
