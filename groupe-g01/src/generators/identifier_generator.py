
from z3 import String, Solver, sat, StringVal

from src.specifications.identifier import identifier_spec


def generate_valid_identifiers(count=10):
    """
    Generate valid identifiers using Z3.
    """

    s = String("identifier")
    solver = Solver()

    solver.add(identifier_spec(s))

    results = []

    while len(results) < count:

        if solver.check() != sat:
            break

        model = solver.model()

        value = model.eval(
            s,
            model_completion=True
        ).as_string()

        results.append(value)

        # Avoid duplicate results
        solver.add(s != StringVal(value))

    return results


if __name__ == "__main__":

    identifiers = generate_valid_identifiers(10)

    print("\nGenerated valid identifiers:")

    for i, identifier in enumerate(identifiers, 1):
        print(f"{i}. {identifier}")

    print(f"\nTotal generated: {len(identifiers)}")
