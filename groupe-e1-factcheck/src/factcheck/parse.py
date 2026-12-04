"""Comprend une phrase chiffrée en français à l'aide de règles simples.

Principe : refuser plutôt que deviner. Si la phrase contient une négation, une
comparaison, une variation, plusieurs valeurs ou une unité non gérée, ``refus``
donne la raison et rien n'est vérifié. Sinon la lecture reste une proposition :
l'utilisateur la confirme ou la corrige.
"""

import re

from factcheck.dates import KINDS

# clé : (propriété, unité SI attendue, symbole affiché, facteur symbole -> SI, mots-clés)
PROPERTIES = {
    "population": ("P1082", "Q199", "habitants", 1, r"habitants?|population"),
    "visiteurs": ("P1174", "Q199", "visiteurs", 1, r"visiteurs?|fréquentation"),
    "effectif": ("P1128", "Q199", "employés", 1, r"salariés|employés|collaborateurs|emploie"),
    "superficie": ("P2046", "Q25343", "km²", 1e6, r"superficie"),
    "altitude": ("P2044", "Q11573", "m", 1, r"culmine|culminait|altitude"),
    "longueur": ("P2043", "Q11573", "km", 1000, r"longueur|long(?:ue)?"),
    "hauteur": ("P2048", "Q11573", "m", 1, r"haute?|hauteur"),
}
_DIMENSION = {"Q199": "nombre", "Q25343": "surface", "Q11573": "distance"}

_MONTHS = (r"janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|"
           r"novembre|décembre")

# (motif, raison) : la première règle qui s'applique arrête la lecture.
_REFUSALS = [
    (r"(?<![\w-])(?:ne|pas|jamais|aucune?|ni|non|faux)(?![\w-])|(?<!\w)n['’]",
     "Négation : seules les affirmations positives sont vérifiées."),
    (r"\bav(?:\.|ant)\s*J|J\.\s*-?\s*C|\bJC\b",
     "Les dates exprimées par rapport à J.-C. ne sont pas gérées."),
    (r"\bil y a\b", "« il y a » : les dates relatives ne sont pas gérées."),
    (r"\b(?:augment|diminu|baiss|progress|recul|chut|gagn|perd|grandi|rétréci|doubl|tripl)\w*"
     r"|\b(?:hausse|croissance|moitié|fois|tiers|quarts?)\b|\bcro(?:[iî]t|iss)\w*|\bpass\w+ de\b"
     r"|%|pour ?cent",
     "Variation ou proportion : seule une valeur absolue peut être vérifiée."),
    (r"(?<!près de )\b(?:au moins|au plus|(?<!plus ou )moins|plus(?! ou moins)|avant|après|depuis|"
     r"jusqu|entre|au-delà|au-dessus|au-dessous|sous (?:les|la barre)|à peine|guère|frôle\w*|"
     r"dépass\w+|supérieure?|inférieure?|maximum|minimum|record|devance)\b",
     "Comparaison ou borne (« plus de », « au moins », « avant »…) non gérée."),
    (r"\d\s*(?:ans?|années?|mois|jours?|heures?|minutes?|semaines?|siècles?)\b"
     r"|\b(?:dure|duré|durée|âgée?)\b", "Les durées et les âges ne sont pas gérés."),
    (r"\bsiècles?\b|\bannées \d|\bvers\b", "Date imprécise : donnez une année exacte."),
    (r"\b(?:devrait|pourrait|serait|aurait|mesurerait|compterait)\b",
     "Affirmation au conditionnel : rien à vérifier avec certitude."),
    (r"\b(?:l'an|l’an|l'année|l’année) (?:dernier|dernière|prochain|prochaine|passée?)\b"
     r"|\bcette année\b", "Date relative : donnez l'année en chiffres."),
    (r"densité|/\s*km|\bpar (?:km|kilomètre|an|jour|mois)\b|\bchaque (?:an|année|jour|mois)\b|\ben moyenne\b",
     "Les densités, moyennes et rythmes ne sont pas gérés."),
    (r"\b(?:premier|première|deuxième|second|seconde|troisième|dernière?)\b|\b\d+(?:e|ème)\b",
     "Les classements ne sont pas gérés par la saisie libre."),
    (r"\d\s*(?:(?-i:M|Mds?|k)\s*)?(?:(?:milliards?|millions?|milliers?|mille)\s*)?(?:(?:de |d['’])\s*)?"
     r"(?:(?:mm|millimètres?|miles?|nautiques|pieds?|pouces?|yards?|tonnes?|kg|kilos?|grammes?|"
     r"euros?|dollars?|degrés?|litres?|m³|m3|km³|km\s*/\s*h|acres?|années-lumière)(?!\w)|€|\$|°)",
     "Unité non gérée (acceptées : m, cm, km, m², km², hectares, effectifs)."),
    (r"(?<![\w])[-−–]\s*\d", "Les valeurs négatives et les intervalles ne sont pas gérés."),
]

_NUMBER = re.compile(
    r"(?<![\w.,])(?P<number>\d{1,3}(?:[   .]\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?)"
    r"(?:\s*(?P<scale>milliards?|millions?|milliers?|mille|(?-i:Mds?|M))(?![\w²]))?"
    r"(?:\s*(?:de |d['’])?\s*(?P<unit>(?:km²|km2|kilomètres? carrés?|m²|m2|mètres? carrés?|hectares?|ha|"
    r"km|kilomètres?|cm|centimètres?|mètres?|m|habitants?|visiteurs?|salariés|employés|"
    r"collaborateurs|personnes)(?![\w²³])))?", re.I)
_SCALES = {"milliard": 1e9, "md": 1e9, "million": 1e6, "m": 1e6, "millier": 1e3, "mille": 1e3}
# unité écrite : (dimension, facteur vers m, m² ou unité)
_UNITS = {"km²": ("surface", 1e6), "km2": ("surface", 1e6), "kilomètre carré": ("surface", 1e6),
          "m²": ("surface", 1), "m2": ("surface", 1), "mètre carré": ("surface", 1),
          "hectare": ("surface", 1e4), "ha": ("surface", 1e4),
          "km": ("distance", 1000), "kilomètre": ("distance", 1000),
          "cm": ("distance", 0.01), "centimètre": ("distance", 0.01),
          "m": ("distance", 1), "mètre": ("distance", 1)}
_YEAR_BEFORE = re.compile(rf"(?:\b(?:en|année|{_MONTHS}|mi|fin|début)[\s-]*|\()$", re.I)
_DAY_AFTER = re.compile(rf"(?:er)?\s*(?:{_MONTHS})\b", re.I)
_VERB = re.compile(r"\s+(?:mesure|mesurait|compte|comptait|comptera|culmine|culminait|emploie|"
                   r"a reçu|reçoit|a accueilli|accueille|a été \w+|s'est \w+|date de|fut|ouvrit|"
                   r"s'étend|est|fait|atteint|possède|a)\b", re.I)
_APPROX = re.compile(r"\b(environ|près de|à peu près|presque|plus ou moins|quelque)\b", re.I)
_MOUNTAIN = re.compile(r"^(?:mont|pic|volcan|aiguille|colline|col)\b", re.I)
_LINEAR = re.compile(r"\b(?:pont|viaduc|tunnel|barrage|canal|muraille|autoroute|route|rue|"
                     r"avenue|piste|plage)\b", re.I)


class _Refusal(Exception):
    pass


def _word(key):
    # Normalise le pluriel : « kilomètres carrés » -> « kilomètre carré ».
    return " ".join(w if w in ("ha",) else w.rstrip("s") for w in key.lower().split())


def _subject(text):
    subject = re.sub(r"^(?:en|au|durant|pendant)\s[^,]*,\s*", "", text, flags=re.I)
    possessive = re.match(r"(?:la|l['’])\s*(?:population|superficie|hauteur|longueur|altitude)\s+"
                          r"(?:de la |de l['’]|du |des |de |d['’])(.+)", subject, re.I)
    if possessive:
        subject = possessive[1]
    subject = _VERB.split(subject, maxsplit=1)[0]
    return re.sub(r"^(?:le |la |les |l'|l’)", "", subject, flags=re.I).strip(" .,;:")


def _numbers(text):
    """Nombres de la phrase, hors jours du mois."""
    found = []
    for match in _NUMBER.finditer(text):
        raw, end = match["number"], match.end("number")
        if re.match(r"[.,]\d", text[end:]):
            raise _Refusal("Nombre illisible : écrivez par exemple 1 429 000 ou 1,429.")
        if not match["scale"] and _DAY_AFTER.match(text, end):
            continue
        digits = re.sub(r"[   ]", "", raw)
        if "," in digits:
            digits = digits.replace(".", "").replace(",", ".")
        elif re.fullmatch(r"\d{1,3}(\.\d{3})+", digits):
            # « 522.228 » : milliers. « 1.429 milliard » ou « 0.500 » : indécidable.
            if match["scale"] or digits.startswith("0"):
                raise _Refusal(f"« {raw} » est ambigu : utilisez la virgule pour les décimales.")
            digits = digits.replace(".", "")
        found.append((match, float(digits)))
    return found


def _property(text, subject, unit):
    """Clé de propriété d'après les mots-clés puis, à défaut, l'unité."""
    keys = [k for k, spec in PROPERTIES.items()
            if re.search(rf"(?<![\w-])(?:{spec[4]})(?![\w-])", text, re.I)]
    if len(keys) > 1:
        raise _Refusal(f"Plusieurs grandeurs dans la phrase ({', '.join(keys)}) : "
                       "vérifiez-les une par une.")
    dimension, factor = _UNITS.get(unit, ("nombre" if unit else None, 1))
    measured = re.search(r"\b(?:mesure|mesurait|mesurée?|fait|atteint)\b", text, re.I)
    if keys:
        key = keys[0]
    elif dimension == "surface":
        key = "superficie"
    elif dimension == "distance" and factor == 1000 and measured:
        key = "longueur"
    elif dimension == "distance" and factor <= 1 and (measured or re.search(r"\bmètres\b", text, re.I)):
        if _LINEAR.search(subject):
            raise _Refusal("Précisez « de haut » ou « de long » : les deux sont possibles.")
        key = "altitude" if _MOUNTAIN.search(subject) else "hauteur"
    elif measured and dimension is None:
        raise _Refusal("Unité manquante : précisez par exemple m, km ou km².")
    else:
        raise _Refusal("Hors périmètre : aucune grandeur prise en charge n'a été reconnue.")
    expected = _DIMENSION[PROPERTIES[key][1]]
    if dimension is None and expected != "nombre":
        raise _Refusal("Unité manquante : précisez par exemple m, km ou km².")
    if dimension not in (None, expected):
        raise _Refusal(f"L'unité écrite ne correspond pas à la grandeur « {key} ».")
    return key


def _read(text, subject):
    for pattern, reason in _REFUSALS:
        if re.search(pattern, text, re.I):
            raise _Refusal(reason)
    numbers = _numbers(text)
    kinds = [k for k, spec in KINDS.items() if re.search(spec[2], text, re.I)]
    quantity = any(m["unit"] or m["scale"] for m, _ in numbers) or any(
        re.search(rf"(?<![\w-])(?:{spec[4]})(?![\w-])", text, re.I) for spec in PROPERTIES.values())
    if kinds and quantity:
        raise _Refusal("La phrase mêle une date et une grandeur : vérifiez-les une par une.")
    if len(kinds) > 1:
        raise _Refusal("Plusieurs événements dans la phrase : vérifiez-les un par un.")
    if not numbers:
        raise _Refusal("Aucune valeur chiffrée à vérifier.")

    if kinds:  # l'année est ici la valeur annoncée
        if _APPROX.search(text):
            raise _Refusal("Date approximative : donnez une année exacte.")
        if len(numbers) > 1:
            raise _Refusal("Plusieurs dates ou nombres : une seule année à la fois.")
        match, value = numbers[0]
        if not re.fullmatch(r"[1-9]\d{2,3}", match["number"]):
            raise _Refusal("Aucune année exacte reconnue.")
        return kinds[0], int(value), None

    years, values = [], []
    for match, value in numbers:
        if (not match["scale"] and not match["unit"] and re.fullmatch(r"1\d{3}|20\d{2}", match["number"])
                and _YEAR_BEFORE.search(text[:match.start()])):
            years.append(int(value))
        else:
            values.append((match, value))
    if len(set(years)) > 1:
        raise _Refusal("Plusieurs années : une seule à la fois.")
    if len(values) > 1:
        raise _Refusal("Plusieurs valeurs chiffrées : une seule à la fois.")
    if not values:
        raise _Refusal("Aucune valeur chiffrée à vérifier.")
    match, value = values[0]
    unit = _word(match["unit"]) if match["unit"] else None
    key = _property(text, subject, unit)
    scale = (match["scale"] or "").lower().rstrip("s")
    value *= _SCALES.get("md" if scale == "md" else scale, 1)
    value *= _UNITS.get(unit, (None, 1))[1] / PROPERTIES[key][3]
    if value <= 0:
        raise _Refusal("La valeur doit être strictement positive.")
    return key, float(f"{value:.12g}"), years[0] if years else None


def parse(sentence):
    text = " ".join(sentence.split())
    subject = _subject(text)
    prop = value = year = reason = None
    try:
        prop, value, year = _read(text, subject)
        if not subject:
            raise _Refusal("Sujet de la phrase non reconnu.")
    except _Refusal as refusal:
        prop = value = year = None
        reason = str(refusal)
    return {"sujet": subject, "propriete": prop, "valeur": value, "annee": year,
            "approximatif": bool(_APPROX.search(text)), "refus": reason}
