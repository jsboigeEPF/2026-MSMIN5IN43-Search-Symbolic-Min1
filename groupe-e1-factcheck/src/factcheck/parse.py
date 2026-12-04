"""Comprend une phrase chiffrée en français à partir de gabarits complets.

Principe : refuser plutôt que deviner. Une phrase n'est lue que si elle correspond en
entier à un gabarit (sujet, verbe, valeur, unité, date facultative) ; tout mot restant
provoque un refus. Ce n'est pas une garantie : le sujet reste un texte libre, filtré par
des listes de mots admis et refusés. La lecture est une proposition que l'utilisateur confirme.
"""

import re

# clé : (propriété, unité SI attendue, symbole affiché, facteur symbole -> SI)
PROPERTIES = {
    "population": ("P1082", "Q199", "habitants", 1),
    "visiteurs": ("P1174", "Q199", "visiteurs", 1),
    "effectif": ("P1128", "Q199", "employés", 1),
    "superficie": ("P2046", "Q25343", "km²", 1e6),
    "altitude": ("P2044", "Q11573", "m", 1),
    "longueur": ("P2043", "Q11573", "km", 1000),
    "hauteur": ("P2048", "Q11573", "m", 1),
}
# Ces motifs ne servent qu'à expliquer le refus d'une phrase hors gabarit : la sûreté
# repose sur les gabarits, pas sur cette liste.
_HINTS = [
    (r"(?<![\w-])(?:ne|pas|jamais|aucune?|ni|non|faux)(?![\w-])|(?<!\w)n['’]",
     "Négation : seules les affirmations positives sont vérifiées."),
    (r"\bav(?:\.|ant)\s*J|J\.\s*-?\s*C|\bJC\b",
     "Les dates exprimées par rapport à J.-C. ne sont pas gérées."),
    (r"\bil y a\b", "« il y a » : les dates relatives ne sont pas gérées."),
    (r"\b(?:augment|diminu|baiss|progress|recul|chuté|chutent|gagn|perd|grandi|rétréci|doubl|tripl)\w*"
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

_SCALES = {"milliard": 1e9, "md": 1e9, "million": 1e6, "m": 1e6, "millier": 1e3, "mille": 1e3}
# unité écrite : (dimension, facteur vers m, m² ou unité)
_UNITS = {"km²": ("surface", 1e6), "km2": ("surface", 1e6), "kilomètre carré": ("surface", 1e6),
          "m²": ("surface", 1), "m2": ("surface", 1), "mètre carré": ("surface", 1),
          "hectare": ("surface", 1e4), "ha": ("surface", 1e4),
          "km": ("distance", 1000), "kilomètre": ("distance", 1000),
          "cm": ("distance", 0.01), "centimètre": ("distance", 0.01),
          "m": ("distance", 1), "mètre": ("distance", 1)}
EXAMPLES = ("Formulations acceptées, par exemple : « La tour Eiffel mesure 330 m. », "
            "« En 2020, Lyon comptait 522 228 habitants. », « La superficie de la France est "
            "de 643 801 km². », « La tour Eiffel a été inaugurée en 1889. »")

# Passé ou futur : sans année, la valeur actuelle ne répond pas à la phrase.
_NOT_PRESENT = r"\b(?:comptait|comptaient|comptera|mesurait|culminait|employait|était|a été mesurée?)\b"

_MONTHS = (r"(?:janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|"
           r"novembre|décembre)")
_YEAR = r"(?:1\d{3}|20\d{2})"
_APPROX_WORDS = r"(?:environ|près de|à peu près|presque|plus ou moins|quelque)"
_N = (rf"(?:(?P<approx>{_APPROX_WORDS}) )?"
      r"(?P<number>\d{1,3}(?:[   .]\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?)"
      r"(?: ?(?P<scale>milliards?|millions?|milliers?|mille|(?-i:Mds?|M))(?![\w²]))?")
_LENGTH = r" ?(?P<unit>km|kilomètres?|cm|centimètres?|mètres?|m)"
_AREA = r" ?(?P<unit>km²|km2|kilomètres? carrés?|m²|m2|mètres? carrés?|hectares?|ha)"
_OF = r"(?:de la |de l'|de |du |des |d')"
_S = r"(?P<subject>.+?)"
_PERIMETER = "dans son aire métropolitaine"
# Le périmètre est en fin de phrase, ou suivi seulement d'une date.
_PERIMETER_AT = re.compile(rf" {_PERIMETER}(?=$| (?:en|au 1er janvier) {_YEAR}$| mi-{_YEAR}$)", re.I)
_SIDE = r"(?: (?P<side>de haut|de hauteur|d'altitude|de long|de longueur))?"
_SIDES = {"de haut": "hauteur", "de hauteur": "hauteur", "d'altitude": "altitude",
          "de long": "longueur", "de longueur": "longueur"}


def _people(words):
    return rf"(?: (?:de |d')?|(?<=\d) )(?:{words})"


# Dates admises selon la grandeur : une période partielle (« en août » pour des
# visiteurs) n'est pas une année.
_IN_YEAR = rf"en (?P<y1>{_YEAR})|(?:durant|pendant|au cours de) l'année (?P<y2>{_YEAR})"
_SNAPSHOT = (rf"{_IN_YEAR}|au 1er janvier (?P<y3>{_YEAR})|mi-(?P<y4>{_YEAR})"
             rf"|au recensement de (?P<y5>{_YEAR})")
_MEASURE_DATE = rf"{_IN_YEAR}|en {_MONTHS} (?P<y6>{_YEAR})"
_DATES = {"population": _SNAPSHOT, "effectif": _IN_YEAR, "visiteurs": _IN_YEAR}


def _templates():
    """(grandeur ou None si l'unité décide, expression sans date)."""
    people = _people("habitants")
    yield "population", rf"{_S} (?:compte(?: aujourd'hui)?|comptait|comptera|a) {_N}{people}"
    # Pluriel réservé à quelques pays : « Les Jeunes comptent » ne doit pas passer.
    yield "population", (rf"(?P<subject>les (?:États-Unis|Pays-Bas|Philippines|Maldives|Seychelles|"
                         rf"Comores|Bahamas)) (?:comptent(?: aujourd'hui)?|comptaient) "
                         rf"{_N}{people}")
    yield "population", rf"{_S} a une population de {_N}{people}"
    yield "population", rf"la population {_OF}{_S} (?:est|était) de {_N}(?:{people})?"
    yield "population", rf"il y a {_N}{people} (?:à|au|aux|en) {_S}"
    yield "visiteurs", rf"{_S} (?:a reçu|a accueilli) {_N}{_people('visiteurs')}"
    yield "effectif", (rf"{_S} (?:emploie|employait) {_N}"
                       rf"{_people('salariés|employés|collaborateurs|personnes')}")
    yield "superficie", rf"la superficie {_OF}{_S} (?:est|était) de {_N}{_AREA}"
    yield "superficie", rf"{_S} (?:a une superficie de|s'étend sur) {_N}{_AREA}"
    yield "altitude", rf"{_S} (?:culmine|culminait) à {_N}{_LENGTH}(?: d'altitude)?"
    for key, adjective in (("altitude", None), ("hauteur", "haute?"), ("longueur", "long(?:ue)?")):
        article = "l'" if key == "altitude" else "la "
        yield key, rf"{article}{key} {_OF}{_S} (?:est|était) de {_N}{_LENGTH}"
        yield key, rf"{_S} a une {key} de {_N}{_LENGTH}"
        if adjective:
            yield key, rf"{_S}(?: est|,) {adjective} de {_N}{_LENGTH}"
    yield None, rf"{_S} (?:mesure|mesurait|fait|a été mesurée? à) {_N}{_LENGTH}{_SIDE}"


_KIND_VERBS = {
    "naissance": r"est née?", "mort": r"est (?:morte?|décédée?)",
    "debut": r"a (?:commencé|débuté|éclaté)",
    "fin": r"s'est (?:terminée?|achevée?)|a (?:pris fin|fini)",
    "evenement": r"a eu lieu|s'est (?:déroulée?|tenue?|passée?)",
    "creation": r"a été (?:fondée?|créée?|construite?|bâtie?)",
    "ouverture": r"a été (?:inaugurée?|ouverte?)|a ouvert(?: ses portes)?|ouvrit",
}
_WHEN = (rf"(?:en (?:{_MONTHS} )?|le (?:1er|\d{{1,2}}) {_MONTHS} )"
         r"(?P<year>[1-9]\d{2,3})")

# Mots admis dans un sujet, en plus des mots à majuscule.
_LINKS = {"de", "du", "des", "d", "la", "le", "les", "l", "sur", "sous"}
_NOUNS = set("tour mont pic volcan colline aiguille col musée château pont viaduc tunnel barrage "
             "canal ville commune région département pays fleuve rivière lac mer île cathédrale "
             "basilique église palais arc triomphe révolution guerre bataille mondiale française "
             "première seconde statue mur université gare parc place abbaye phare opéra".split())
# « La chute du mur » est un événement ; hors des dates, « chute » reste refusé.
_EVENT_NOUNS = {"chute"}
# Refusés même avec une majuscule (début de phrase).
_BANNED = set("il elle on ce cet cette ces certains certaines aucun aucune nul nulle seul seule "
              "seuls seules selon environ presque quasiment près plus moins pas non ni jamais faux "
              "vrai si quand depuis avant après hier demain aujourd désormais bientôt chaque tous "
              "toutes mais ou et or impossible intox rumeur même surtout enfin ainsi donc car notamment "
              "uniquement déjà encore toujours voici voilà info mythe légende "
              # modalités et discours rapporté
              "peut-être sans probablement sûrement certainement vraiment officiellement "
              "apparemment visiblement soi-disant prétendu prétendue dément démentent affirme "
              "affirment prétend croit pense estime dit nie que qui qu "
              # périmètres et catégories de personnes
              "hors banlieue agglomération périphérie quartier intra "
              "intra-muros métropolitain métropolitaine femme femmes homme hommes jeune jeunes "
              "enfant enfants habitant habitants étudiant étudiants retraités touristes "
              "autrefois jadis naguère anciennement".split())
# Refusés seulement en tête devant « de » : « le nord de la France », pas « Corée du Sud ».
_AREAS = {"nord", "sud", "est", "ouest", "centre", "nord-est", "nord-ouest", "sud-est",
          "sud-ouest"}
# Débuts de noms propres admis devant « de » (liste courte, forcément incomplète).
_HEADS = set("puy côte corée afrique joconde royaume république union île baie golfe pointe "
             "massif chaîne désert vallée forêt".split())
# « mesure N m » sans précision : hauteur seulement pour une construction reconnue.
_BUILT = re.compile(r"\b(?:tour|burj|statue|arc|cathédrale|église|basilique|château|phare|"
                    r"obélisque|gratte-ciel)\b", re.I)
_MOUNTAIN = re.compile(r"^(?:mont|pic|volcan|aiguille|colline|col)\b", re.I)
_LINEAR = re.compile(r"\b(?:mur|pont|viaduc|tunnel|barrage|canal|muraille|autoroute|route|rue|"
                     r"avenue|piste|plage)\b", re.I)


class _Refusal(Exception):
    pass


def _word(key):
    # Normalise le pluriel : « kilomètres carrés » -> « kilomètre carré ».
    return " ".join(w if w == "ha" else w.rstrip("s") for w in key.lower().split())


def _subject(raw, nouns=_NOUNS):
    """Sujet sans article, ou None s'il contient un mot non reconnu."""
    words = [w for w in re.split(r"[ ']", raw) if w]
    if not words or len(words) > 8:
        return None
    for word in words:
        low = word.lower()
        if (low in _BANNED or not re.fullmatch(r"[^\W\d_]+(?:-[^\W\d_]+)*", word)
                or not (word[0].isupper() or low in _LINKS or low in nouns)):
            return None
    if words[0].lower().endswith("ment"):
        return None
    # « Étudiants de Lyon », « La Femme de Paris » : ce qui précède « de » doit être un nom
    # commun reconnu, sinon il qualifie le nom qui suit.
    start = 1 if words[0].lower() in ("le", "la", "les", "l") else 0
    for index in range(start, len(words)):
        if words[index].lower() in ("de", "du", "des", "d"):
            head = [w.lower() for w in words[start:index]]
            if index == start + 1 and head[0] in _AREAS:
                return None
            # Un nom de type peut être suivi d'un nom propre : « cathédrale Notre-Dame de ».
            if head and head[0] not in (nouns | _HEADS) and any(
                    w not in (nouns | _LINKS) for w in head):
                return None
            break
    name = re.sub(r"^(?:(?:le|la|les) |l')", "", raw, flags=re.I)
    # Un nom commun seul (« la ville ») ne désigne aucune entité.
    if name.lower() in nouns or name.lower() in _LINKS:
        return None
    return name


def _value(match, key):
    raw, scale = match["number"], match["scale"]
    digits = re.sub(r"[   ]", "", raw)
    if "," in digits:
        digits = digits.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", digits):
        # « 522.228 » : milliers. « 1.429 milliard » ou « 0.500 » : indécidable.
        if scale or digits.startswith("0"):
            raise _Refusal(f"« {raw} » est ambigu : utilisez la virgule pour les décimales.")
        digits = digits.replace(".", "")
    value = float(digits)
    scale = (scale or "").lower().rstrip("s")
    value *= _SCALES.get("md" if scale == "md" else scale, 1)
    unit = match.groupdict().get("unit")
    value *= _UNITS.get(_word(unit) if unit else None, (None, 1))[1] / PROPERTIES[key][3]
    if value <= 0:
        raise _Refusal("La valeur doit être strictement positive.")
    return float(f"{value:.12g}")


def _decide(match, subject):
    """Grandeur d'un « mesure » ou « fait », d'après la précision écrite ou l'unité."""
    if match["side"]:
        return _SIDES[match["side"].lower()]
    if _word(match["unit"]) in ("km", "kilomètre"):
        return "longueur"
    if _LINEAR.search(subject):
        raise _Refusal("Précisez « de haut » ou « de long » : les deux sont possibles.")
    if _MOUNTAIN.search(subject):
        return "altitude"
    if _BUILT.search(subject):
        return "hauteur"
    raise _Refusal("Précisez « de haut » ou « d'altitude » : la grandeur ne peut pas être devinée.")


def _quantity(text):
    for template_key, body in _templates():
        keys = [template_key] if template_key else ["altitude", "hauteur", "longueur"]
        date = _DATES.get(keys[0], _MEASURE_DATE)
        # La date est en tête ou en fin de phrase, jamais les deux.
        for pattern in (rf"(?:selon l'insee, )?{body}(?: (?:{date}))?",
                        rf"(?:selon l'insee, )?(?:{date}),? {body}"):
            match = re.fullmatch(pattern, text, re.I)
            if not match:
                continue
            subject = _subject(match["subject"])
            if subject is None:
                continue
            key = template_key or _decide(match, subject)
            year = next((int(v) for k, v in match.groupdict().items()
                         if re.fullmatch(r"y\d", k) and v), None)
            if year and "aujourd'hui" in text.lower():
                continue  # « aujourd'hui » et une année se contredisent
            if year is None and re.search(_NOT_PRESENT, text, re.I):
                raise _Refusal("Phrase au passé ou au futur sans année : précisez l'année "
                               "(« en 2020 »), la valeur actuelle ne permettrait pas de la juger.")
            if key == "visiteurs" and year is None:
                raise _Refusal("Précisez l'année de la fréquentation (« en 2024 »).")
            return subject, key, _value(match, key), year, bool(match["approx"])
    return None


def _date(text):
    for kind, verbs in _KIND_VERBS.items():
        match = re.fullmatch(rf"{_S} (?:{verbs}) {_WHEN}", text, re.I)
        if match:
            subject = _subject(match["subject"], _NOUNS | _EVENT_NOUNS)
            if subject is not None:
                return subject, kind, int(match["year"]), None, False
    return None


def _reason(text):
    return next((reason for pattern, reason in _HINTS if re.search(pattern, text, re.I)),
                "Phrase non reconnue : un mot ou une tournure sort des gabarits.")


def parse(sentence):
    text = " ".join(sentence.replace("’", "'").split()).removesuffix(".").rstrip()
    perimeter = None
    text, found = _PERIMETER_AT.subn("", text)
    if found:
        perimeter = _PERIMETER
    try:
        read = _date(text) or _quantity(text)
        if read and perimeter and read[1] != "population":
            raise _Refusal("« dans son aire métropolitaine » n'est gérée que pour une population.")
        if not read:
            raise _Refusal(_reason(text))
    except _Refusal as refusal:
        return {"sujet": "", "propriete": None, "valeur": None, "annee": None,
                "approximatif": False, "perimetre": None,
                "refus": f"{refusal} {EXAMPLES}"}
    subject, prop, value, year, approximate = read
    return {"sujet": subject, "propriete": prop, "valeur": value, "annee": year,
            "approximatif": approximate, "perimetre": perimeter, "refus": None}
