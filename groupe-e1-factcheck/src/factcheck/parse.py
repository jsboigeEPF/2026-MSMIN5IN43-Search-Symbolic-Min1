"""Comprend une phrase chiffrée en français à l'aide de règles simples.

Le résultat est une proposition : l'utilisateur la confirme ou la corrige.
"""

import re

from factcheck.dates import KINDS

# clé : (propriété, unité SI attendue, symbole affiché, facteur symbole -> SI, mots-clés)
PROPERTIES = {
    "population": ("P1082", "Q199", "habitants", 1, r"habitants?|population"),
    "visiteurs": ("P1174", "Q199", "visiteurs", 1, r"visiteurs?|fréquentation"),
    "effectif": ("P1128", "Q199", "employés", 1, r"salariés|employés|collaborateurs|emploie"),
    "superficie": ("P2046", "Q25343", "km²", 1e6, r"km²|km2|superficie"),
    "altitude": ("P2044", "Q11573", "m", 1, r"culmine|altitude"),
    "longueur": ("P2043", "Q11573", "km", 1000, r"longueur|\blong(?:ue)?\b|\bkm\b"),
    "hauteur": ("P2048", "Q11573", "m", 1, r"mesure|\bhaute?\b|hauteur|mètres|\bm\b"),
}
_NUMBER = re.compile(r"(?<![\w,.])(\d{1,3}(?:[   .]\d{3})+|\d+)(,\d+)?"
                     r"(?:\s*(milliards?|millions?|mille))?(?![\w])", re.I)
_SCALES = {"milliard": 1e9, "million": 1e6, "mille": 1e3}
_YEAR = re.compile(r"\b(?:en|janvier|mi-|fin|début)[\s-]*((?:19|20)\d{2})\b", re.I)
_VERB = re.compile(r"\s+(?:mesure|mesurait|compte|comptait|comptera|culmine|emploie|a reçu|"
                   r"a accueilli|a été \w+|s'est \w+|date de|fut|s'étend|est|fait|atteint|possède|a)\b", re.I)
_APPROX = re.compile(r"\b(environ|près de|presque|plus ou moins|quelque)\b", re.I)


def parse(sentence):
    text = " ".join(sentence.split())
    years = _YEAR.findall(text)
    year = int(years[0]) if years else None

    prop = next((key for key, spec in PROPERTIES.items() if re.search(spec[4], text, re.I)), None)

    kind = None if prop else next((k for k, spec in KINDS.items()
                                   if re.search(spec[2], text, re.I)), None)

    numbers = []
    for match in _NUMBER.finditer(text):
        whole, decimal, scale = match.groups()
        value = float(re.sub(r"\D", "", whole) + (decimal or "").replace(",", "."))
        if not scale and not decimal and year == value:
            continue
        if not scale and re.match(r"(er)?\s*(janvier|février|mars|avril|mai|juin|juillet|août|"
                                  r"septembre|octobre|novembre|décembre)", text[match.end(1):].lstrip(), re.I):
            continue
        numbers.append(round(value * _SCALES.get((scale or "").lower().rstrip("s"), 1), 4))

    subject = re.sub(r"^(?:en|au|depuis)\s[^,]*,\s*", "", text, flags=re.I)
    possessive = re.match(r"(?:la|l')\s*(?:population|superficie|hauteur|longueur|altitude)\s+"
                          r"(?:de la |de l'|du |des |de |d')(.+)", subject, re.I)
    if possessive:
        subject = possessive[1]
    subject = _VERB.split(subject, maxsplit=1)[0]
    subject = re.sub(r"^(?:le |la |les |l'|l’)", "", subject, flags=re.I).strip(" .,;:")

    value = numbers[0] if numbers else None
    if kind:  # l'année est ici la valeur annoncée
        dated = re.findall(r"(?<![\d,.])([1-9]\d{2,3})(?![,.]?\d)", text)
        prop, value, year = kind, int(dated[-1]) if dated else None, None

    return {"sujet": subject, "propriete": prop, "valeur": value,
            "annee": year, "approximatif": bool(_APPROX.search(text))}
