import itertools

import pytest

from cartago.baselines import dsatur, num_colors
from cartago.chromatic import STRATEGIES, chromatic_number
from cartago.exact import exact_dsatur
from cartago.generators import gnp, radio_interference_graph
from cartago.verifier import verify_clique, verify_coloring


@pytest.mark.parametrize("strategy", STRATEGIES)
def test_strategies_find_known_chromatic_numbers(small_graphs, strategy):
    for g, chi in small_graphs:
        r = chromatic_number(g, strategy, "int", "clique_prec", timeout_s=30)
        assert r.optimal and r.status == "optimal", (g.name, strategy)
        assert r.lower == r.upper == chi, (g.name, strategy, r.lower, r.upper, chi)
        assert verify_coloring(g.n, g.edges, r.colors).valid
        assert verify_clique(g.edges, r.clique)


@pytest.mark.parametrize("strategy,encoding", list(itertools.product(STRATEGIES[:3], ("int", "onehot", "bv"))))
def test_agree_with_oracle_on_random_graphs(strategy, encoding):
    for seed in range(5):
        g = gnp(16, 0.4, seed)
        truth = exact_dsatur(g)
        assert truth.optimal
        r = chromatic_number(g, strategy, encoding, "clique", timeout_s=30)
        assert r.optimal and r.upper == truth.k


def test_bounds_invariant_and_timeout_honesty():
    g = gnp(150, 0.5, 3)
    r = chromatic_number(g, "dichotomy", "int", "none", timeout_s=0.5)
    assert r.lower <= r.upper
    assert verify_coloring(g.n, g.edges, r.colors).valid
    assert r.status == "timeout" and not r.optimal and r.lower < r.upper


def test_radio_instance_proves_optimality():
    g = radio_interference_graph(60, seed=2, shadowing_db=8.0)
    r = chromatic_number(g, "dichotomy", "int", "clique_prec", timeout_s=60)
    assert r.optimal and r.lower == r.upper
    assert r.upper <= num_colors(dsatur(g))  # jamais pire que la baseline


def test_unknown_strategy_rejected():
    with pytest.raises(ValueError):
        chromatic_number(gnp(5, 0.5, 0), "magic")


def test_optimize_timeout_never_claims_optimality():
    # Mesuré : Optimize ne termine pas en 0,2 s sur G(45, 0.5) (chi = 9) ; il doit alors
    # rendre les bornes initiales (clique, DSATUR) et le statut "timeout".
    g = gnp(45, 0.5, 1)
    r = chromatic_number(g, "optimize", "int", "clique", timeout_s=0.2)
    assert r.status == "timeout" and not r.optimal and r.lower < r.upper
    assert verify_coloring(g.n, g.edges, r.colors).valid
