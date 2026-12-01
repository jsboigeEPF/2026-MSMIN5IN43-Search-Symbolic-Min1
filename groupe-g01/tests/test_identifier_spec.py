
from z3 import String, Solver, sat, StringVal

from src.specifications.identifier import identifier_spec


def check_identifier(value):
    s = String("test_identifier")
    solver = Solver()

    solver.add(s == StringVal(value))
    solver.add(identifier_spec(s))

    return solver.check() == sat


def test_valid_identifiers():
    assert check_identifier("ABC123")
    assert check_identifier("hello1")
    assert check_identifier("A12345")
    assert check_identifier("Test2026")


def test_invalid_identifiers():
    assert not check_identifier("123ABC")
    assert not check_identifier("AB@123")
    assert not check_identifier("ABC")
    assert not check_identifier("ABCDEFGHIJK")


def test_boundary_lengths():
    assert check_identifier("ABC123")
    assert check_identifier("ABCDEFGHIJ")
    assert not check_identifier("ABCDE")
    assert not check_identifier("ABCDEFGHIJK")
