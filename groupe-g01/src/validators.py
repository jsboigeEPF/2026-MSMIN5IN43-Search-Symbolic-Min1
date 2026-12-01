"""Validateurs de chaînes indépendants du générateur SMT."""

import re
from collections.abc import Callable


_IDENTIFIER = re.compile(r"[A-Za-z][A-Za-z0-9]{5,9}")

# Hypothèses provisoires à aligner sur les spécifications du groupe.
# E-mail ASCII simplifié : segments locaux séparés par des points,
# labels de domaine sans tiret aux extrémités, suffixe d'au moins deux lettres.
_EMAIL = re.compile(
    r"[A-Za-z0-9_+-]+(?:\.[A-Za-z0-9_+-]+)*@"
    r"(?:[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?\.)+[A-Za-z]{2,}"
)
# Plaque : structure AA-000-AA, sans exclusions de lettres ou de séries.
_LICENSE_PLATE = re.compile(r"[A-Z]{2}-[0-9]{3}-[A-Z]{2}")
# Numéro synthétique : forme compacte de 15 chiffres, sans contrôle de clé.
_SOCIAL_SECURITY_NUMBER = re.compile(r"[0-9]{15}")


def validate_identifier(value: str) -> bool:
    """Vérifie un identifiant ASCII de 6 à 10 caractères."""
    return _IDENTIFIER.fullmatch(value) is not None


def validate_email(value: str) -> bool:
    """Vérifie le sous-ensemble ASCII provisoire des adresses e-mail."""
    return _EMAIL.fullmatch(value) is not None


def validate_license_plate(value: str) -> bool:
    """Vérifie la structure provisoire d'une plaque."""
    return _LICENSE_PLATE.fullmatch(value) is not None


def validate_social_security_number(value: str) -> bool:
    """Vérifie la longueur et l'alphabet du format synthétique provisoire."""
    return _SOCIAL_SECURITY_NUMBER.fullmatch(value) is not None


VALIDATORS: dict[str, Callable[[str], bool]] = {
    "identifier": validate_identifier,
    "email": validate_email,
    "license_plate": validate_license_plate,
    "social_security_number": validate_social_security_number,
}
