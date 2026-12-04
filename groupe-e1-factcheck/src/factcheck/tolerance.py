"""Tolérance tirée de la précision écrite (data/protocole.md, section 4)."""

import re

CAP = 0.03
_SCALES = {"": 1, "millier": 1e3, "million": 1e6, "milliard": 1e9}


def tolerance(written, approximate=False):
    """« 8,7 millions » -> demi-unité du dernier chiffre significatif, relative, plafonnée.

    Les zéros décimaux sont significatifs (« 91,60 »), pas les zéros finaux d'un entier
    (« 158 000 »).
    """
    match = re.fullmatch(r"(\d{1,3}(?:\s\d{3})+|\d+)(?:,(\d+))?(?:\s+(millier|million|milliard)s?)?",
                         written.strip())
    if not match:
        raise ValueError(f"Nombre non reconnu : {written!r}")
    if approximate:
        return CAP
    whole, decimals, scale = re.sub(r"\s", "", match[1]), match[2], match[3] or ""
    value = float(f"{whole}.{decimals or 0}")
    if not value:
        raise ValueError("Valeur nulle.")
    if decimals:
        unit = 10.0 ** -len(decimals)
    else:
        unit = 10 ** (len(whole) - len(whole.rstrip("0")))
    return min(unit / 2 / value, CAP) if _SCALES[scale] else CAP
