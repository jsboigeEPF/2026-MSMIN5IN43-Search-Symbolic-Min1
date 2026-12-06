import networkx as nx

from cartago.baselines import greedy_clique
from cartago.generators import apollonian, gnp, mycielski_k, queen, radio_interference_graph


def test_deterministic_given_seed():
    assert gnp(30, 0.3, 5).edges == gnp(30, 0.3, 5).edges
    assert gnp(30, 0.3, 5).edges != gnp(30, 0.3, 6).edges
    assert radio_interference_graph(40, 3).edges == radio_interference_graph(40, 3).edges


def test_gnp_extremes():
    assert gnp(10, 0.0, 0).m == 0
    assert gnp(10, 1.0, 0).m == 45


def test_apollonian_is_planar_triangulation():
    g = apollonian(40, seed=2)
    G = nx.Graph(list(g.edges))
    assert nx.check_planarity(G)[0]
    assert g.m == 3 * g.n - 6  # triangulation planaire maximale


def test_mycielski_is_triangle_free_with_expected_size():
    g = mycielski_k(4)  # Grötzsch : 11 sommets, 20 arêtes
    assert (g.n, g.m) == (11, 20)
    assert len(greedy_clique(g)) == 2


def test_queen_graph_sizes():
    assert queen(5).n == 25 and queen(5).m == 160  # cf. queen5_5.col (25,160)
    assert queen(8).m == 728  # cf. queen8_8.col (64,728)


def test_radio_graph_density_grows_with_threshold_relaxation():
    sparse = radio_interference_graph(60, 1, threshold_dbm=-60.0)
    dense = radio_interference_graph(60, 1, threshold_dbm=-80.0)
    assert dense.m > sparse.m
    assert radio_interference_graph(60, 1, clusters=3).meta["clusters"] == 3


def test_radio_shadowing_changes_graph_but_stays_deterministic():
    a = radio_interference_graph(80, 4, shadowing_db=8.0)
    assert a.edges == radio_interference_graph(80, 4, shadowing_db=8.0).edges
    assert a.edges != radio_interference_graph(80, 4).edges
