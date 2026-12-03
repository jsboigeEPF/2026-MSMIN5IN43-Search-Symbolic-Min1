"""Export generated SMT examples using the shared JSON case schema."""
import json
from pathlib import Path

from src.generators.all_formats import generate_cases

def export_all_formats_dataset(output_path=None, count_per_format=10):
    cases = generate_cases(count_per_format)
    document = {"total": len(cases), "cases": cases}
    if output_path is None:
        output_path = Path(__file__).resolve().parents[2] / "results" / "all_formats_dataset.json"
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return document

if __name__ == "__main__":
    export_all_formats_dataset()
