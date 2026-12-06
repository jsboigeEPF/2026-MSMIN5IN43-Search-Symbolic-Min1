import itertools

import pytest

from cartago.generators import complete, cycle, gnp
from cartago.exact import exact_dsatur
from cartago.graph import Graph
from cartago.verifier import verify_coloring
from cartago.z3_models import ENCODINGS, SYMMETRIES, solve_k

COMBOS = list(itertools.product(ENCODINGS, SYMMETRIES))


@pytest.mark.parametrize("encoding,symmetry", COMBOS)
def test_sat_at_chi_unsat_below(small_graphs, encoding, symmetry):
    """Sur chaque graphe à chi connu : SAT à chi (coloration vérifiée), UNSAT à chi-1."""
    for g, chi in small_graphs:
        if chi == 0:
            continue
        ok = solve_k(g, chi, encoding, symmetry, timeout_s=30)
        assert ok.status == "sat", (g.name, chi)
        assert verify_coloring(g.n, g.edges, ok.colors, max_colors=chi).valid
        if chi >= 2:
            ko = solve_k(g, chi - 1, encoding, symmetry, timeout_s=30)
            assert ko.status == "unsat", (g.name, chi - 1, encoding, symmetry)


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_degenerate_cases(encoding):
    empty = Graph.from_edges(0, [])
    assert solve_k(empty, 0, encoding).status == "sat"
    assert solve_k(Graph.from_edges(3, [(0, 1)]), 0, encoding).status == "unsat"
    assert solve_k(Graph.from_edges(1, []), 1, encoding).status == "sat"
    assert solve_k(complete(5), 4, encoding, "clique").status == "unsat"  # clique > k


@pytest.mark.parametrize("encoding", ENCODINGS)
def test_odd_cycle_two_colors_unsat_even_cycle_sat(encoding):
    assert solve_k(cycle(9), 2, encoding).status == "unsat"
    assert solve_k(cycle(10), 2, encoding).status == "sat"


@pytest.mark.parametrize("symmetry", SYMMETRIES)
def test_all_symmetries_agree_with_independent_oracle_on_random_graphs(symmetry):
    """Recoupement avec le branch & bound sans Z3 : les coupes de symétrie ne doivent
    jamais changer la satisfiabilité (elles sont valides par construction)."""
    for seed in range(8):
        g = gnp(14, 0.35, seed)
        chi = exact_dsatur(g).k
        assert solve_k(g, chi, "int", symmetry, timeout_s=30).status == "sat"
        if chi > 1:
            assert solve_k(g, chi - 1, "int", symmetry, timeout_s=30).status == "unsat"


def test_timeout_yields_unknown_not_a_wrong_answer():
    g = gnp(120, 0.5, 1)
    r = solve_k(g, 14, "int", "none", timeout_s=0.05)
    assert r.status == "unknown" and r.colors is None  # mesuré : ~0,2 s, jamais SAT/UNSAT
    assert r.seconds < 5  # le timeout est bien respecté (à la construction du modèle près)


def test_unknown_encoding_and_symmetry_rejected():
    with pytest.raises(ValueError):
        solve_k(cycle(4), 2, "nope")
    with pytest.raises(ValueError):
        solve_k(cycle(4), 2, "int", "nope")
