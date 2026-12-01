
import json
from pathlib import Path

from src.generators.identifier_generator import (
    generate_valid_identifiers,
)

from src.generators.invalid_identifier_generator import (
    generate_invalid_identifiers,
)


def export_identifier_dataset(output_path=None):
    """
    Generate valid and invalid identifiers,
    then export them into a JSON dataset.
    """

    valid_values = generate_valid_identifiers(10)
    invalid_values = generate_invalid_identifiers()

    dataset = {
        "format": "identifier",
        "total": len(valid_values) + len(invalid_values),
        "valid_count": len(valid_values),
        "invalid_count": len(invalid_values),
        "cases": []
    }

    # Add valid identifiers
    for value in valid_values:
        dataset["cases"].append({
            "format": "identifier",
            "input": value,
            "expected": True,
            "violated_constraint": None
        })

    # Add invalid identifiers
    for item in invalid_values:
        dataset["cases"].append({
            "format": "identifier",
            "input": item["input"],
            "expected": False,
            "violated_constraint": item["violated_constraint"]
        })

    # Default output directory: groupe-g01/results/
    if output_path is None:
        output_path = (
            Path(__file__).resolve().parents[2]
            / "results"
            / "identifier_dataset.json"
        )
    else:
        output_path = Path(output_path)

    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(
            dataset,
            file,
            indent=4,
            ensure_ascii=False
        )

    print(f"Dataset exported to: {output_path}")
    print(f"Total cases: {dataset['total']}")
    print(f"Valid cases: {dataset['valid_count']}")
    print(f"Invalid cases: {dataset['invalid_count']}")

    return dataset


if __name__ == "__main__":
    export_identifier_dataset()
