
from z3 import (
    String,
    Length,
    Range,
    Union,
    Star,
    Concat,
    InRe,
    And,
    Plus,
    Re,
)


def _range_union(*ranges):
    result = ranges[0]
    for item in ranges[1:]:
        result = Union(result, item)
    return result


def _matches(s, regex):
    return InRe(s, regex)


def identifier_spec(s):
    """
    SMT specification for an identifier.

    Rules:
    1. Length between 6 and 10 characters.
    2. First character must be a letter.
    3. Only letters and digits are allowed.
    """

    letter = Union(
        Range("A", "Z"),
        Range("a", "z")
    )
    digit = Range("0", "9")
    alphanumeric = Union(letter, digit)
    pattern = Concat(letter, Star(alphanumeric))
    return And(Length(s) >= 6, Length(s) <= 10, InRe(s, pattern))


def email_spec(s):
    """ASCII email subset shared with validate_email (not full RFC 5322)."""
    letters = _range_union(Range("A", "Z"), Range("a", "z"))
    digits = Range("0", "9")
    local_char = _range_union(letters, digits, Range("_", "_"), Range("+", "+"), Range("-", "-"))
    atom = Plus(local_char)
    local = Concat(atom, Star(Concat(Re("."), atom)))
    domain_char = _range_union(letters, digits)
    label = Concat(domain_char, Star(_range_union(domain_char, Range("-", "-"))), domain_char)
    # A single-character label is also permitted.
    label = Union(domain_char, label)
    tld = Concat(letters, letters, Star(letters))
    # Ensure final label is alphabetic and at least two characters.
    prefix_domain = Concat(label, Star(Concat(Re("."), label)), Re("."), tld)
    return _matches(s, Concat(local, Re("@"), prefix_domain))


def license_plate_spec(s):
    letters = Range("A", "Z")
    digits = Range("0", "9")
    return _matches(s, Concat(letters, letters, Re("-"), digits, digits, digits, Re("-"), letters, letters))


def social_security_number_spec(s):
    digit = Range("0", "9")
    return _matches(s, Concat(*([digit] * 15)))

