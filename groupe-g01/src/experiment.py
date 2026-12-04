
"""End-to-end experimental evaluation for the G01 project.

This module orchestrates the existing SMT generator and differential-testing
harness without modifying Membre 1 or Membre 2 implementations.
"""

from __future__ import annotations

import csv
import json
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


OUTCOMES = (
    "true_positive",
    "true_negative",
    "false_positive",
    "false_negative",
)

NON_COMPARABLE = (
    "unknown",
    "unknown_format",
    "malformed",
)


def build_experiment_report(
    differential_report: dict[str, Any],
    generation_seconds: float | None,
    evaluation_seconds: float | None,
    dataset_path: str | Path,
    solver_check_seconds: float | None = None,
    solver_check_calls: int | None = None,
) -> dict[str, Any]:
    """Build global and per-format experimental metrics."""

    results = differential_report["results"]
    summary = differential_report["summary"]

    per_format: dict[str, Counter] = defaultdict(Counter)
    constraint_coverage: Counter = Counter()
    constraint_coverage_by_format: dict[str, Counter] = defaultdict(Counter)

    for item in results:
        name = item.get("format") or "unknown"
        status = item["status"]

        per_format[name][status] += 1

        constraint = item.get("violated_constraint")

        if constraint:
            constraint_name = str(constraint)

            constraint_coverage[constraint_name] += 1
            constraint_coverage_by_format[name][constraint_name] += 1

    formats = {}

    for name in sorted(per_format):
        counts = per_format[name]

        comparable = sum(
            counts[outcome] for outcome in OUTCOMES
        )

        divergence_count = (
            counts["false_positive"]
            + counts["false_negative"]
        )

        formats[name] = {
            "total": sum(counts.values()),
            "comparable": comparable,

            **{
                outcome: counts[outcome]
                for outcome in OUTCOMES
            },

            **{
                status: counts[status]
                for status in NON_COMPARABLE
            },

            "divergence_count": divergence_count,

            "divergence_rate": (
                100.0 * divergence_count / comparable
                if comparable
                else None
            ),
        }

    return {
        "project": "G01 - SMT Strings validator testing",

        "dataset": str(dataset_path),

        "metrics_definition": {
            "true_positive":
                "SMT valide et validateur Python accepte",

            "true_negative":
                "SMT invalide et validateur Python rejette",

            "false_positive":
                "SMT invalide mais validateur Python accepte",

            "false_negative":
                "SMT valide mais validateur Python rejette",

            "divergence_rate":
                "100 * (false_positive + false_negative) / comparable",

            "non_comparable":
                "unknown, unknown_format et malformed sont exclus du taux",
        },

        "summary": summary,

        "per_format": formats,

        "constraint_coverage": dict(
            sorted(constraint_coverage.items())
        ),

        "constraint_coverage_by_format": {
            name: dict(sorted(counts.items()))
            for name, counts in sorted(
                constraint_coverage_by_format.items()
            )
        },

        "performance": {
            "generation_and_export_seconds": (
                round(generation_seconds, 6)
                if generation_seconds is not None
                else None
            ),

            "differential_evaluation_seconds": (
                round(evaluation_seconds, 6)
                if evaluation_seconds is not None
                else None
            ),

            "total_seconds": (
                round(
                    generation_seconds + evaluation_seconds,
                    6,
                )
                if (
                    generation_seconds is not None
                    and evaluation_seconds is not None
                )
                else None
            ),

            "solver_check_seconds": (
                round(solver_check_seconds, 6)
                if solver_check_seconds is not None
                else None
            ),

            "solver_check_calls": solver_check_calls,

            "generation_timing_note": (
                "Temps non disponible pour le jeu de données préexistant."
                if generation_seconds is None
                else "Inclut les appels Z3 et l'export JSON."
            ),

            "solver_timing_note": (
                "Mesure cumulative des appels Solver.check() pendant la génération."
                if solver_check_seconds is not None
                else "Non disponible pour le jeu de données préexistant."
            ),
        },

        "limitations": [
            "Les résultats dépendent des spécifications SMT et des validateurs fournis.",
            "Les formats e-mail et numéro synthétique sont des sous-ensembles simplifiés.",
            "Les cas invalides sont produits par mutations ciblées, pas par exploration exhaustive.",
            "Les résultats unknown, malformed et unknown_format ne sont pas comparés.",
            "Le temps de résolution Z3 n'est pas isolé du temps global de génération.",
        ],
    }


def _write_csv(
    path: Path,
    rows: list[dict[str, Any]],
) -> None:
    """Export test results to CSV."""

    fields = [
        "index",
        "format",
        "input",
        "expected",
        "actual",
        "status",
        "violated_constraint",
        "reason",
    ]

    with path.open(
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as stream:

        writer = csv.DictWriter(
            stream,
            fieldnames=fields,
            extrasaction="ignore",
        )

        writer.writeheader()
        writer.writerows(rows)


def _make_charts(
    report: dict[str, Any],
    output_dir: Path,
) -> list[str]:
    """Create experimental charts using Matplotlib."""

    try:
        import matplotlib

        matplotlib.use("Agg")

        import matplotlib.pyplot as plt

    except ImportError:
        return []

    created: list[str] = []

    formats = report["per_format"]
    names = list(formats)

    if not names:
        return created

    # Chart 1: differential test outcomes by format.

    fig, ax = plt.subplots(figsize=(10, 5))

    x = list(range(len(names)))
    width = 0.18

    for offset, outcome in enumerate(OUTCOMES):

        values = [
            formats[name][outcome]
            for name in names
        ]

        positions = [
            value + (offset - 1.5) * width
            for value in x
        ]

        ax.bar(
            positions,
            values,
            width=width,
            label=outcome.replace("_", " "),
        )

    ax.set_xticks(x)

    ax.set_xticklabels(
        names,
        rotation=18,
        ha="right",
    )

    ax.set_ylabel("Number of test cases")
    ax.set_title("Differential test results by format")
    ax.legend()

    fig.tight_layout()

    path = output_dir / "outcomes_by_format.png"

    fig.savefig(path, dpi=150)
    plt.close(fig)

    created.append(path.name)

    # Chart 2: divergence rate by format.

    valid_names = [
        name
        for name in names
        if formats[name]["divergence_rate"] is not None
    ]

    if valid_names:

        rates = [
            formats[name]["divergence_rate"]
            for name in valid_names
        ]

        fig, ax = plt.subplots(figsize=(9, 4.5))

        x = list(range(len(valid_names)))

        # Show divergence rates as visible points.
        ax.scatter(
            x,
            rates,
            s=100,
            marker="o",
            zorder=3,
            label="Divergence rate",
        )

        # Draw a reference line at 0%.
        ax.axhline(
            y=0,
            linestyle="--",
            linewidth=1,
            alpha=0.6,
        )

        # Display percentage labels.
        for position, rate in zip(x, rates):

            ax.annotate(
                f"{rate:.1f}%",
                xy=(position, rate),
                xytext=(0, 12),
                textcoords="offset points",
                ha="center",
                fontsize=11,
                fontweight="bold",
            )

        ax.set_xticks(x)
        ax.set_xticklabels(
            valid_names,
            rotation=18,
            ha="right",
        )

        ax.set_ylim(-5, 15)
        ax.set_ylabel("Divergence rate (%)")
        ax.set_title("Divergence rate by format")

        ax.legend()
        ax.grid(axis="y", alpha=0.25)

        fig.tight_layout()

        path = (
            output_dir / "divergence_rate_by_format.png"
        )

        fig.savefig(path, dpi=150)
        plt.close(fig)

        created.append(path.name)

    # Chart 3: invalid constraint coverage by format.

    coverage = report.get("constraint_coverage_by_format", {})

    if coverage:

        constraint_names = sorted({
            constraint
            for counts in coverage.values()
            for constraint in counts
        })

        if constraint_names:

            fig, ax = plt.subplots(figsize=(10, 5))

            x = list(range(len(names)))
            bottom = [0] * len(names)

            for constraint in constraint_names:

                values = [
                    coverage.get(name, {}).get(constraint, 0)
                    for name in names
                ]

                ax.bar(
                    x,
                    values,
                    bottom=bottom,
                    label=constraint.replace("_", " "),
                )

                # Display values inside the stacked bars.
                for i, value in enumerate(values):

                    if value > 0:
                        ax.text(
                            i,
                            bottom[i] + value / 2,
                            str(value),
                            ha="center",
                            va="center",
                            fontsize=9,
                        )

                bottom = [
                    bottom[i] + values[i]
                    for i in range(len(names))
                ]

            ax.set_xticks(x)
            ax.set_xticklabels(
                names,
                rotation=18,
                ha="right",
            )

            ax.set_ylabel("Number of invalid test cases")
            ax.set_title("Invalid constraint coverage by format")
            ax.legend(title="Violated constraint")
            ax.grid(axis="y", alpha=0.25)

            fig.tight_layout()

            path = (
                output_dir / "constraint_coverage_by_format.png"
            )

            fig.savefig(path, dpi=150)
            plt.close(fig)

            created.append(path.name)

    # Always return a list, even if no chart was generated.
    return created


def run_experiment(
    count_per_format: int = 10,
    output_dir: str | Path | None = None,
    make_plots: bool = True,
) -> dict[str, Any]:
    """Run generation, differential evaluation and reporting."""

    from src.generators.export_all_formats import (
        export_all_formats_dataset,
    )

    from src.generators import all_formats

    from src.differential_test import (
        run_differential_tests,
    )

    project_root = Path(__file__).resolve().parents[1]

    result_dir = (
        Path(output_dir)
        if output_dir is not None
        else project_root / "results"
    )

    if not result_dir.is_absolute():
        result_dir = project_root / result_dir

    result_dir.mkdir(
        parents=True,
        exist_ok=True,
    )

    dataset_path = (
        result_dir / "all_formats_dataset.json"
    )

    # Instrument Solver.check() without modifying
    # Membre 1's generator.

    original_solver = all_formats.Solver

    solver_timing = {
        "seconds": 0.0,
        "calls": 0,
    }

    class TimedSolver:

        def __init__(self, *args, **kwargs):
            self._solver = original_solver(
                *args,
                **kwargs,
            )

        def __getattr__(self, name):
            return getattr(
                self._solver,
                name,
            )

        def check(self, *args, **kwargs):

            check_start = time.perf_counter()

            try:
                return self._solver.check(
                    *args,
                    **kwargs,
                )

            finally:
                solver_timing["seconds"] += (
                    time.perf_counter() - check_start
                )

                solver_timing["calls"] += 1

    all_formats.Solver = TimedSolver

    start = time.perf_counter()

    try:

        document = export_all_formats_dataset(
            output_path=dataset_path,
            count_per_format=count_per_format,
        )

    finally:

        all_formats.Solver = original_solver

    generation_seconds = (
        time.perf_counter() - start
    )

    # Run differential evaluation.

    start = time.perf_counter()

    differential = run_differential_tests(
        dataset_path
    )

    evaluation_seconds = (
        time.perf_counter() - start
    )

    # Build the experimental report.

    report = build_experiment_report(
        differential,
        generation_seconds,
        evaluation_seconds,
        dataset_path,
        solver_check_seconds=solver_timing["seconds"],
        solver_check_calls=solver_timing["calls"],
    )

    report["summary"]["generated_cases"] = (
        document["total"]
    )

    # Generate charts.
    # The fallback [] prevents NoneType unpacking errors.

    report["charts"] = (
        _make_charts(report, result_dir) or []
        if make_plots
        else []
    )

    # Export JSON report.

    report_path = (
        result_dir / "experiment_report.json"
    )

    report_path.write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
        ) + "\n",
        encoding="utf-8",
    )

    # Export CSV files.

    _write_csv(
        result_dir / "test_results.csv",
        differential["results"],
    )

    _write_csv(
        result_dir / "divergences.csv",
        differential["divergences"],
    )

    # List generated artifacts.

    report["artifacts"] = [
        "all_formats_dataset.json",
        "experiment_report.json",
        "test_results.csv",
        "divergences.csv",
        *report["charts"],
    ]

    # Rewrite report after adding artifact names.

    report_path.write_text(
        json.dumps(
            report,
            indent=2,
            ensure_ascii=False,
        ) + "\n",
        encoding="utf-8",
    )

    return report
