import pytest

from cartago.generators import complete, cycle, mycielski, petersen  # noqa: F401
from cartago.graph import Graph


@pytest.fixture
def small_graphs():
    """(graphe, nombre chromatique connu) : vérité terrain théorique."""
    grotzsch = mycielski(mycielski(Graph.from_edges(2, [(0, 1)], "K2")))
    return [
        (Graph.from_edges(0, [], "vide"), 0),
        (Graph.from_edges(1, [], "K1"), 1),
        (Graph.from_edges(5, [], "stable5"), 1),
        (Graph.from_edges(2, [(0, 1)], "K2"), 2),
        (cycle(4), 2),
        (cycle(5), 3),
        (cycle(7), 3),
        (complete(4), 4),
        (complete(5), 5),
        (petersen(), 3),
        (grotzsch, 4),  # Grötzsch : triangle-free, chi = 4
    ]
