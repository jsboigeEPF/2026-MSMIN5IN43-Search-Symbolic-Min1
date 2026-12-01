
from z3 import (
    String,
    Length,
    Range,
    Union,
    Star,
    Concat,
    InRe,
    And
)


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

    pattern = Concat(
        letter,
        Star(alphanumeric)
    )

    return And(
        Length(s) >= 6,
        Length(s) <= 10,
        InRe(s, pattern)
    )
