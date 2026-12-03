from src.differential_test import run_differential_tests
from src.generators.all_formats import SPECS, generate_cases, generate_valid
from src.validators import VALIDATORS


def test_each_smt_spec_generates_unique_values_accepted_by_python():
    for name in SPECS:
        values = generate_valid(name, 3)
        assert len(values) == len(set(values)) == 3
        assert all(VALIDATORS[name](value) for value in values)


def test_mutations_are_rejected_and_shared_schema_is_complete():
    cases = generate_cases(2)
    assert {case["format"] for case in cases} == set(SPECS)
    assert all(set(case) == {"format", "input", "expected", "violated_constraint"} for case in cases)
    report = run_differential_tests(cases)
    assert report["summary"]["comparable"] == len(cases)
    assert report["summary"]["divergence_count"] == 0


def test_differential_harness_reads_exported_dataset_envelope(tmp_path):
    from src.generators.export_all_formats import export_all_formats_dataset

    path = tmp_path / "dataset.json"
    dataset = export_all_formats_dataset(path, count_per_format=2)
    report = run_differential_tests(path)
    assert report["summary"]["total"] == dataset["total"]
    assert report["summary"]["malformed"] == 0
    assert report["summary"]["divergence_count"] == 0
