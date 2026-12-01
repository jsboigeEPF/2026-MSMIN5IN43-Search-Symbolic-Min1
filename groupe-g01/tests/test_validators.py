import json

import pytest

from src.differential_test import run_differential_tests
from src.validators import (
    validate_email,
    validate_identifier,
    validate_license_plate,
    validate_social_security_number,
)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("ABC123", True),
        ("a123456789", True),
        ("abcdef", True),
        ("A1234", False),
        ("a1234567890", False),
        ("", False),
        ("123ABC", False),
        ("AB@123", False),
        ("AB_123", False),
        ("ÉBC123", False),
        ("ABC12١", False),
        ("ABC123\n", False),
    ],
)
def test_identifier(value, expected):
    assert validate_identifier(value) is expected


@pytest.mark.parametrize(
    ("validator", "value", "expected"),
    [
        (validate_email, "a@b.invalid", True),
        (validate_email, "test.a+1@sub-zone.example.invalid", True),
        (validate_email, "a..b@example.invalid", False),
        (validate_email, "a@-example.invalid", False),
        (validate_email, "a@example.x", False),
        (validate_email, "é@example.invalid", False),
        (validate_license_plate, "ZZ-000-ZZ", True),
        (validate_license_plate, "ZZ-999-ZZ", True),
        (validate_license_plate, "zz-000-zz", False),
        (validate_license_plate, "ZZ-00-ZZ", False),
        (validate_license_plate, "ZZ 000 ZZ", False),
        (validate_social_security_number, "0" * 15, True),
        (validate_social_security_number, "0" * 14, False),
        (validate_social_security_number, "0" * 16, False),
        (validate_social_security_number, "0" * 14 + "０", False),
    ],
)
def test_provisional_formats(validator, value, expected):
    assert validator(value) is expected


def case(value, expected, constraint=None, format_name="identifier"):
    return {
        "format": format_name,
        "input": value,
        "expected": expected,
        "violated_constraint": constraint,
    }


def test_classifies_all_four_comparable_outcomes():
    cases = [
        case("ABC123", True),
        case("123ABC", False, "first_character"),
        case("AB@123", False, "invalid_character", format_name="too_permissive"),
        case("ABC123", True, format_name="too_strict"),
    ]
    report = run_differential_tests(
        iter(cases),
        {
            "identifier": validate_identifier,
            "too_permissive": lambda value: len(value) == 6,
            "too_strict": lambda value: len(value) == 10,
        },
    )
    assert report["summary"] == {
        "total": 4,
        "comparable": 4,
        "true_positive": 1,
        "true_negative": 1,
        "false_positive": 1,
        "false_negative": 1,
        "unknown": 0,
        "unknown_format": 0,
        "malformed": 0,
        "divergence_count": 2,
        "divergence_rate": 50.0,
    }
    assert report["divergences"] == [
        dict(cases[2], index=3, actual=True, status="false_positive"),
        dict(cases[3], index=4, actual=False, status="false_negative"),
    ]
    json.dumps(report)


@pytest.mark.parametrize(
    ("record", "status"),
    [
        (case(None, "unknown"), "unknown"),
        (case("ABC123", "unknown"), "unknown"),
        (case("ABC123", True, format_name="unregistered"), "unknown_format"),
        (case("ABC123", 1), "malformed"),
        (case(None, False), "malformed"),
        (case("ABC123", True, []), "malformed"),
        (case("ABC123", True, format_name=" "), "malformed"),
        ({"format": "identifier", "input": "ABC123", "expected": True}, "malformed"),
        (42, "malformed"),
    ],
)
def test_excludes_non_comparable_records(record, status):
    def unexpected_call(value):
        pytest.fail("Un cas non comparable a appelé le validateur")

    report = run_differential_tests([record], {"identifier": unexpected_call})
    assert report["results"][0]["status"] == status
    assert report["results"][0]["actual"] is None
    assert report["summary"][status] == 1
    assert report["summary"]["comparable"] == 0
    assert report["summary"]["divergence_rate"] is None
    assert report["divergences"] == []


def test_skipped_cases_do_not_dilute_divergence_rate():
    report = run_differential_tests(
        [case("AB@123", False), case(None, "unknown"), {}],
        {"identifier": lambda value: True},
    )
    assert report["summary"]["total"] == 3
    assert report["summary"]["comparable"] == 1
    assert report["summary"]["divergence_rate"] == 100.0


def test_accepts_single_dictionary_and_json(tmp_path):
    record = case("ABC123", True)
    report = run_differential_tests(record)
    path = tmp_path / "cases.json"
    path.write_text(json.dumps([record], indent=2), encoding="utf-8")
    assert report["summary"]["true_positive"] == 1
    assert run_differential_tests(json.dumps(record)) == report
    assert run_differential_tests(path) == report


def test_reads_jsonl_and_keeps_valid_rows_after_an_error(tmp_path):
    lines = [
        json.dumps(case("ABC123", True)),
        "",
        "{ invalide",
        "[]",
        json.dumps(case("AB@123", False, "invalid_character")),
    ]
    path = tmp_path / "cases.jsonl"
    path.write_text("\n".join(lines), encoding="utf-8-sig")
    report = run_differential_tests(path)
    assert run_differential_tests("\n".join(lines)) == report
    assert [row["status"] for row in report["results"]] == [
        "true_positive",
        "malformed",
        "malformed",
        "true_negative",
    ]


def test_jsonl_requires_an_object_even_for_a_single_row(tmp_path):
    path = tmp_path / "cases.jsonl"
    path.write_text(json.dumps([case("ABC123", True)]), encoding="utf-8")
    report = run_differential_tests(path)
    assert report["summary"]["malformed"] == 1
    assert report["summary"]["comparable"] == 0


def test_reports_corrupt_json_document_once(tmp_path):
    path = tmp_path / "cases.json"
    path.write_text("[\n{ invalide\n]", encoding="utf-8")
    report = run_differential_tests(path)
    assert report["summary"]["total"] == report["summary"]["malformed"] == 1
