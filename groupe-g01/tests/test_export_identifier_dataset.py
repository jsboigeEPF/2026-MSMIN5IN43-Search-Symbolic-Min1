
import json

from src.generators.export_identifier_dataset import (
    export_identifier_dataset,
)

from src.generators.invalid_identifier_generator import (
    is_valid_identifier,
)


def test_export_creates_json_file(tmp_path):
    output_file = tmp_path / "identifier_dataset.json"

    export_identifier_dataset(output_file)

    assert output_file.exists()

    with output_file.open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    assert dataset["format"] == "identifier"
    assert len(dataset["cases"]) == dataset["total"]


def test_export_counts_are_consistent(tmp_path):
    output_file = tmp_path / "identifier_dataset.json"

    dataset = export_identifier_dataset(output_file)

    assert dataset["valid_count"] == 10
    assert dataset["invalid_count"] == 16
    assert dataset["total"] == 26


def test_exported_data_matches_smt_specification(tmp_path):
    output_file = tmp_path / "identifier_dataset.json"

    dataset = export_identifier_dataset(output_file)

    for item in dataset["cases"]:
        actual_validity = is_valid_identifier(item["input"])

        assert actual_validity == item["expected"]


def test_exported_cases_have_required_fields(tmp_path):
    output_file = tmp_path / "identifier_dataset.json"

    dataset = export_identifier_dataset(output_file)

    for item in dataset["cases"]:
        assert set(item.keys()) == {
            "format",
            "input",
            "expected",
            "violated_constraint",
        }

        assert item["format"] == "identifier"
