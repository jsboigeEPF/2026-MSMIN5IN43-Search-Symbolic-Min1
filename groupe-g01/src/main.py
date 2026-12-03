"""Point d'entrée principal : génération SMT + tests différentiels."""
import sys
from pathlib import Path
import json

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from src.generators.export_all_formats import export_all_formats_dataset
from src.differential_test import run_differential_tests


def main() -> None:
    dataset_path = Path("results/all_formats_dataset.json")
    document = export_all_formats_dataset()
    print(f"[1/2] Dataset généré : {document['total']} cas -> {dataset_path}")
    report = run_differential_tests(dataset_path)
    print("[2/2] Résumé des tests différentiels :")
    print(json.dumps(report["summary"], indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
