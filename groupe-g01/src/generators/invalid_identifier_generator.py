
from z3 import String, StringVal, Solver, sat, Not

from src.specifications.identifier import identifier_spec


def is_valid_identifier(value):
    """
    Check whether a string satisfies the identifier SMT specification.
    """
    s = String("identifier_check")
    solver = Solver()

    solver.add(s == StringVal(value))
    solver.add(identifier_spec(s))

    return solver.check() == sat


def generate_invalid_identifiers():
    """
    Generate invalid identifiers using targeted mutations.
    Z3 is used to verify that each generated value is invalid.
    """

    valid_seeds = [
        "ABC123",
        "hello1",
        "Test2026",
        "Python99",
    ]

    candidates = []

    for seed in valid_seeds:

        # 1. First character is a digit
        candidates.append({
            "input": "1" + seed[1:],
            "expected": False,
            "violated_constraint": "invalid_first_character"
        })

        # 2. Contains an invalid character
        candidates.append({
            "input": seed[:2] + "@" + seed[3:],
            "expected": False,
            "violated_constraint": "invalid_character"
        })

        # 3. Length is too short
        candidates.append({
            "input": seed[:5],
            "expected": False,
            "violated_constraint": "too_short"
        })

        # 4. Length is too long
        candidates.append({
            "input": seed + "ABCDE",
            "expected": False,
            "violated_constraint": "too_long"
        })

    # Keep only values confirmed invalid by Z3
    results = []
    seen = set()

    for candidate in candidates:
        value = candidate["input"]

        if value not in seen and not is_valid_identifier(value):
            results.append(candidate)
            seen.add(value)

    return results


if __name__ == "__main__":

    invalid_identifiers = generate_invalid_identifiers()

    print("\nGenerated invalid identifiers:\n")

    for i, item in enumerate(invalid_identifiers, 1):
        print(
            f"{i}. {item['input']} "
            f"| Expected: {item['expected']} "
            f"| Reason: {item['violated_constraint']}"
        )

    print(f"\nTotal generated: {len(invalid_identifiers)}")
