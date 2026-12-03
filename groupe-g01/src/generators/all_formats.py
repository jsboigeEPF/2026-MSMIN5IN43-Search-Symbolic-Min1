"""SMT-backed generation for the four documented ASCII format subsets."""
from z3 import Solver, String, StringVal, sat

from src.specifications.identifier import (
    identifier_spec, email_spec, license_plate_spec,
    social_security_number_spec,
)

SPECS = {
    "identifier": identifier_spec,
    "email": email_spec,
    "license_plate": license_plate_spec,
    "social_security_number": social_security_number_spec,
}

def generate_valid(format_name, count=10):
    if format_name not in SPECS:
        raise ValueError(f"Unknown format: {format_name}")
    value = String("value")
    solver = Solver()
    solver.add(SPECS[format_name](value))
    result = []
    while len(result) < count and solver.check() == sat:
        item = solver.model().eval(value, model_completion=True).as_string()
        result.append(item)
        solver.add(value != StringVal(item))
    return result

def generate_cases(count_per_format=10):
    """Return common-schema records; invalid examples are targeted mutations."""
    cases = []
    seeds = {
        "identifier": ["ABC123", "hello1", "Test2026"],
        "email": ["a@b.invalid", "test+1@example.invalid"],
        "license_plate": ["AB-123-CD", "ZZ-000-ZZ"],
        "social_security_number": ["123456789012345", "000000000000000"],
    }
    bad = {
        "identifier": lambda x: (x[:2] + "@" + x[3:], "invalid_character"),
        "email": lambda x: (x.replace("@", "..@", 1), "invalid_local_part"),
        "license_plate": lambda x: (x[:2] + "@" + x[3:], "invalid_separator"),
        "social_security_number": lambda x: (x[:-1], "wrong_length"),
    }
    for name in SPECS:
        for value in generate_valid(name, count_per_format):
            cases.append(dict(format=name, input=value, expected=True, violated_constraint=None))
        seen = set()
        for seed in seeds[name]:
            value, reason = bad[name](seed)
            if value not in seen:
                seen.add(value)
                cases.append(dict(format=name, input=value, expected=False, violated_constraint=reason))
    return cases
