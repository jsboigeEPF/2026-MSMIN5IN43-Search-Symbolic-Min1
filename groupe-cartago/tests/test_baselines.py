from cartago.baselines import dsatur, first_fit, greedy_clique, largest_first, num_colors
from cartago.exact import exact_dsatur
from cartago.graph import Graph
from cartago.verifier import verify_clique, verify_coloring

from cartago.generators import complete, petersen


def test_baselines_return_valid_colorings(small_graphs):
    for g, chi in small_graphs:
        for fn in (first_fit, dsatur, largest_first):
            col = fn(g)
            r = verify_coloring(g.n, g.edges, col)
            assert r.valid, (g.name, fn.__name__, r.problems)
            assert r.num_colors >= chi


def test_first_fit_bad_order_wastes_a_color():
    g = petersen()
    assert num_colors(first_fit(g, [4, 8, 2, 6, 5, 9, 0, 7, 1, 3])) > 3  # cf. notebook Z3-11


def test_dsatur_optimal_on_bipartite_and_complete():
    assert num_colors(dsatur(complete(6))) == 6
    path = Graph.from_edges(6, [(i, i + 1) for i in range(5)])
    assert num_colors(dsatur(path)) == 2


def test_greedy_clique_is_a_certified_lower_bound(small_graphs):
    for g, chi in small_graphs:
        cl = greedy_clique(g)
        assert verify_clique(g.edges, cl)
        assert len(cl) <= chi


def test_exact_matches_known_chromatic_numbers(small_graphs):
    for g, chi in small_graphs:
        res = exact_dsatur(g)
        assert res.optimal and res.k == chi, (g.name, res.k, chi)
        assert verify_coloring(g.n, g.edges, res.colors).valid


def test_exact_reports_timeout_honestly():
    # Instance trop dure pour 0,2 s : l'optimalité ne doit alors pas être revendiquée.
    from cartago.generators import gnp

    g = gnp(100, 0.5, seed=1)
    res = exact_dsatur(g, time_limit=0.2)
    assert verify_coloring(g.n, g.edges, res.colors).valid
    assert not res.optimal
    assert res.seconds < 5
