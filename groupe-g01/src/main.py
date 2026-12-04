
"""Main entry point for the G01 experimental pipeline."""

import argparse
import json
import sys
from pathlib import Path

# Add the project root to Python's import path.
_PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from src.experiment import run_experiment


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "SMT generation, differential testing "
            "and experimental evaluation."
        )
    )

    parser.add_argument(
        "--count-per-format",
        type=int,
        default=10,
        help="Number of valid SMT strings generated per format.",
    )

    parser.add_argument(
        "--output-dir",
        default=None,
        help="Output directory (default: results/).",
    )

    parser.add_argument(
        "--no-plots",
        action="store_true",
        help="Disable Matplotlib charts.",
    )

    args = parser.parse_args()

    if args.count_per_format < 1:
        parser.error(
            "--count-per-format must be greater than or equal to 1."
        )

    # Run the complete experimental pipeline.
    report = run_experiment(
        count_per_format=args.count_per_format,
        output_dir=args.output_dir,
        make_plots=not args.no_plots,
    )

    # Display differential testing results.
    print("\nDifferential testing summary:")

    print(
        json.dumps(
            report["summary"],
            indent=2,
            ensure_ascii=False,
        )
    )

    # Display execution time.
    print("\nExecution time:")

    print(
        json.dumps(
            report["performance"],
            indent=2,
            ensure_ascii=False,
        )
    )

    # Display generated files.
    print("\nGenerated files:")

    for artifact in report["artifacts"]:
        print(f"- {artifact}")


if __name__ == "__main__":
    main()
