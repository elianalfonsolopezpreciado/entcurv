import networkx as nx

from entcurv import graphs


def test_ring():
    g = graphs.ring(6)
    assert g.number_of_nodes() == 6
    assert nx.is_connected(g)
    assert set(g.nodes()) == set(range(6))


def test_square_lattice():
    g = graphs.square_lattice(3, 4)
    assert g.number_of_nodes() == 12
    assert nx.is_connected(g)


def test_binary_tree():
    g = graphs.binary_tree(3)
    assert nx.is_connected(g)
    assert g.number_of_nodes() == 2 ** (3 + 1) - 1


def test_erdos_renyi_connected():
    g = graphs.erdos_renyi(15, 0.3, seed=42)
    assert nx.is_connected(g)


def test_random_regular_connected_degree():
    g = graphs.random_regular(10, 3, seed=7)
    assert nx.is_connected(g)
    degrees = [d for _, d in g.degree()]
    assert all(d == 3 for d in degrees)


def test_node_labels_are_consecutive_ints():
    for g in [graphs.ring(5), graphs.binary_tree(2), graphs.erdos_renyi(8, 0.5, seed=1)]:
        assert set(g.nodes()) == set(range(g.number_of_nodes()))
