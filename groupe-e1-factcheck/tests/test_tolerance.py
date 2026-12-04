import pytest

from factcheck.tolerance import tolerance


@pytest.mark.parametrize("written,expected", [
    ("8,7 millions", 0.05 / 8.7),
    ("1 452 399", 0.5 / 1452399),
    ("91,60", 0.005 / 91.6),   # le zéro décimal compte
    ("91,6", 0.05 / 91.6),
    ("4 807,47", 0.005 / 4807.47),
    ("158 000", 500 / 158000),  # les zéros d'un entier ne comptent pas
    ("96", 0.5 / 96),
    ("23", 0.5 / 23),
    ("6,0 millions", 0.05 / 6),
    ("300", 0.03),              # plafond
    ("7", 0.03),
])
def test_tolerance_from_written_precision(written, expected):
    assert tolerance(written) == pytest.approx(min(expected, 0.03))


def test_approximate_wording_gives_the_cap():
    assert tolerance("1 452 399", approximate=True) == 0.03


@pytest.mark.parametrize("written", ["", "environ 5", "0", "1.5"])
def test_unreadable_number_is_rejected(written):
    with pytest.raises(ValueError):
        tolerance(written)
