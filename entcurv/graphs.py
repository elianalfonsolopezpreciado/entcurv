"""Graph generators for the underlying network of a toy universe.

Each function returns a connected, relabeled ``networkx.Graph`` whose nodes
are consecutive integers ``0..N-1`` (relabeling keeps the rest of the
package agnostic to the original node type, e.g. lattice coordinates).
"""

from __future__ import annotations

import networkx as nx


def _finalize(g: nx.Graph) -> nx.Graph:
    if g.number_of_nodes() == 0:
        raise ValueError("empty graph")
    if not nx.is_connected(g):
        # keep only the largest connected component so ball/BFS logic
        # never has to deal with unreachable nodes
        largest = max(nx.connected_components(g), key=len)
        g = g.subgraph(largest).copy()
    return nx.convert_node_labels_to_integers(g, ordering="sorted")


def ring(n: int) -> nx.Graph:
    return _finalize(nx.cycle_graph(n))


def path(n: int) -> nx.Graph:
    """An open 1D chain (no wraparound edge), used for the
    bond-dimension-truncation experiment, where a single bond cut needs
    an unambiguous Schmidt decomposition -- a ring's periodicity would
    give every cut two boundaries instead of one."""
    return _finalize(nx.path_graph(n))


def square_lattice(rows: int, cols: int, periodic: bool = False) -> nx.Graph:
    g = nx.grid_2d_graph(rows, cols, periodic=periodic)
    return _finalize(g)


def hex_lattice(rows: int, cols: int) -> nx.Graph:
    g = nx.hexagonal_lattice_graph(rows, cols)
    return _finalize(g)


def binary_tree(depth: int) -> nx.Graph:
    g = nx.balanced_tree(r=2, h=depth)
    return _finalize(g)


def erdos_renyi(n: int, p: float, seed: int | None = None) -> nx.Graph:
    g = nx.erdos_renyi_graph(n, p, seed=seed)
    tries = 0
    while not nx.is_connected(g) and tries < 50:
        seed = None if seed is None else seed + 1
        g = nx.erdos_renyi_graph(n, p, seed=seed)
        tries += 1
    return _finalize(g)


def random_regular(n: int, d: int, seed: int | None = None) -> nx.Graph:
    g = nx.random_regular_graph(d, n, seed=seed)
    return _finalize(g)


GENERATORS = {
    "ring": ring,
    "path": path,
    "square": square_lattice,
    "hex": hex_lattice,
    "tree": binary_tree,
    "er": erdos_renyi,
    "regular": random_regular,
}
