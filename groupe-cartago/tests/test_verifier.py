import ast
import pathlib

from cartago.verifier import verify_clique, verify_coloring

TRIANGLE = [(0, 1), (1, 2), (0, 2)]


def test_valid_coloring_accepted():
    r = verify_coloring(3, TRIANGLE, [0, 1, 2])
    assert r.valid and r.num_colors == 3 and not r.monochrome_edges


def test_monochrome_edge_rejected():
    r = verify_coloring(3, TRIANGLE, [0, 0, 1])
    assert not r.valid and r.monochrome_edges == [(0, 1)]


def test_uncolored_and_negative_rejected():
    assert verify_coloring(3, TRIANGLE, [0, None, 2]).uncolored == [1]
    assert verify_coloring(3, TRIANGLE, [0, -1, 2]).uncolored == [1]


def test_wrong_length_rejected():
    assert not verify_coloring(3, TRIANGLE, [0, 1]).valid
    assert not verify_coloring(3, TRIANGLE, [0, 1, 2, 3]).valid


def test_max_colors_enforced():
    assert not verify_coloring(3, TRIANGLE, [0, 1, 2], max_colors=2).valid
    assert verify_coloring(3, TRIANGLE, [0, 1, 2], max_colors=3).valid


def test_empty_graph_and_isolated_vertices():
    assert verify_coloring(0, [], []).valid
    r = verify_coloring(4, [], [0, 0, 0, 0])
    assert r.valid and r.num_colors == 1


def test_self_loop_never_valid():
    assert not verify_coloring(2, [(1, 1)], [0, 1]).valid


def test_bool_is_not_a_color():
    assert not verify_coloring(2, [(0, 1)], [True, False]).valid


def test_clique_certificate():
    assert verify_clique(TRIANGLE, [0, 1, 2])
    assert not verify_clique([(0, 1), (1, 2)], [0, 1, 2])
    assert not verify_clique(TRIANGLE, [0, 0, 1])


def test_verifier_is_independent_of_solvers():
    src = pathlib.Path(__file__).parents[1] / "src/cartago/verifier.py"
    tree = ast.parse(src.read_text())
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add((node.module or "").split(".")[0])
    assert imported <= {"__future__", "dataclasses"}, imported
