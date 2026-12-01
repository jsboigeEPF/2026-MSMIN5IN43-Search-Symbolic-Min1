
from src.generators.invalid_identifier_generator import (
    generate_invalid_identifiers,
    is_valid_identifier,
)


def test_invalid_identifiers_are_really_invalid():
    """
    Every generated identifier must violate the SMT specification.
    """
    results = generate_invalid_identifiers()

    assert len(results) > 0

    for item in results:
        assert item["expected"] is False
        assert not is_valid_identifier(item["input"])


def test_all_violation_types_are_covered():
    """
    Check that all four mutation categories are represented.
    """
    results = generate_invalid_identifiers()

    reasons = {
        item["violated_constraint"]
        for item in results
    }

    assert reasons == {
        "invalid_first_character",
        "invalid_character",
        "too_short",
        "too_long",
    }


def test_no_duplicate_invalid_identifiers():
    """
    Generated invalid identifiers must be unique.
    """
    results = generate_invalid_identifiers()

    values = [
        item["input"]
        for item in results
    ]

    assert len(values) == len(set(values))


def test_invalid_identifier_data_structure():
    """
    Check the structure of generated test cases.
    """
    results = generate_invalid_identifiers()

    for item in results:
        assert "input" in item
        assert "expected" in item
        assert "violated_constraint" in item

        assert isinstance(item["input"], str)
        assert isinstance(item["expected"], bool)
        assert isinstance(item["violated_constraint"], str)
