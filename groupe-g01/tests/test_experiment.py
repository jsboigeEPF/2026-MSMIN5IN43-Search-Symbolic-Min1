
from src.experiment import build_experiment_report


def test_builds_per_format_metrics_and_excludes_non_comparable():
    differential = {
        "summary": {
            "total": 4,
            "comparable": 3,
            "true_positive": 1,
            "true_negative": 1,
            "false_positive": 1,
            "false_negative": 0,
            "unknown": 1,
            "unknown_format": 0,
            "malformed": 0,
            "divergence_count": 1,
            "divergence_rate": 100 / 3,
        },
        "results": [
            {
                "format": "identifier",
                "status": "true_positive",
                "violated_constraint": None,
            },
            {
                "format": "identifier",
                "status": "true_negative",
                "violated_constraint": "bad_char",
            },
            {
                "format": "identifier",
                "status": "false_positive",
                "violated_constraint": "bad_char",
            },
            {
                "format": "email",
                "status": "unknown",
                "violated_constraint": None,
            },
        ],
    }

    report = build_experiment_report(
        differential,
        0.2,
        0.1,
        "dataset.json",
    )

    identifier = report["per_format"]["identifier"]

    assert identifier["comparable"] == 3
    assert identifier["divergence_count"] == 1

    assert round(
        identifier["divergence_rate"], 2
    ) == 33.33

    assert (
        report["per_format"]["email"]["divergence_rate"]
        is None
    )

    assert report["constraint_coverage"] == {
        "bad_char": 2
    }

    assert report["performance"]["total_seconds"] == 0.3

    assert (
        report["performance"]["solver_check_seconds"]
        is None
    )
