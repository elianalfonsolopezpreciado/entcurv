"""Exact constructions of canonical entangled states with known,
closed-form entanglement structure, used to calibrate K_v against
analytically derived predictions rather than only against itself.

Every state here is built by applying explicit, hand-specified unitary
gates through :class:`entcurv.states.NetworkState`'s existing gate
application machinery -- nothing here bypasses or reimplements the
statevector engine, so an analytical check against these states is a
genuine end-to-end test of ``entropy_of_subset`` / ``curvature_map``,
not a check of some separate code path.

See docs/ANALYTICAL_RESULTS.md for the derivations these constructions
are checked against.
"""

from __future__ import annotations

import math

import networkx as nx
import numpy as np

from .states import NetworkState

_H = (1 / math.sqrt(2)) * np.array([[1, 1], [1, -1]], dtype=np.complex128)
_CNOT = np.array(
    [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]], dtype=np.complex128
)  # basis |control, target>, control major -- entcurv's apply_edge_gate convention


def product_state(graph: nx.Graph) -> NetworkState:
    """|0...0>. Trivial baseline: S(A) = 0 for every region A."""
    return NetworkState(graph)


def bell_pair_state(graph: nx.Graph, u, w) -> NetworkState:
    """A single Bell pair on nodes (u, w); every other qubit stays |0>.

    S(A) = 1 bit iff A contains exactly one of {u, w}; S(A) = 0
    otherwise (both or neither in A).
    """
    state = NetworkState(graph)
    state.apply_node_gate(u, _H)
    state.apply_edge_gate(u, w, _CNOT)
    return state


def ghz_state(graph: nx.Graph, root=None) -> NetworkState:
    """Standard N-qubit GHZ state (|0...0> + |1...1>)/sqrt(2), built via H
    on ``root`` followed by CNOTs along a BFS spanning tree of ``graph``
    (any spanning tree gives the identical final state; the graph's own
    tree is used so preparation stays graph-local, consistent with the
    rest of the model).

    S(A) = 1 bit for every nontrivial proper subset A (0 < |A| < N);
    S(A) = 0 for A = empty or A = V.
    """
    nodes = list(graph.nodes())
    root = nodes[0] if root is None else root
    state = NetworkState(graph)
    state.apply_node_gate(root, _H)
    tree = nx.bfs_tree(graph, root)
    for parent, child in nx.bfs_edges(tree, root):
        state.apply_edge_gate(parent, child, _CNOT)
    return state


def _beamsplitter(remaining: int) -> np.ndarray:
    """4x4 real-orthogonal gate used by w_state's amplitude-cascade
    construction. In the 2-qubit basis |q_k, q_{k+1}>, with the
    "excitation" (if any) assumed to sit on q_k going in: sends
    |10> -> c|10> + s|01> and |01> -> c|01> - s|10> (a rotation on that
    2-dimensional block), identity on |00> and |11> (never populated
    along the actual trajectory starting from a single-excitation state).

    c = sqrt(1/remaining), s = sqrt((remaining-1)/remaining). See
    docs/ANALYTICAL_RESULTS.md for the inductive proof this produces the
    exact, fully permutation-symmetric W_N state after N-1 applications
    with remaining = N, N-1, ..., 2.
    """
    c = math.sqrt(1.0 / remaining)
    s = math.sqrt((remaining - 1) / remaining)
    u = np.eye(4, dtype=np.complex128)
    # basis order: |00>=0, |01>=1, |10>=2, |11>=3
    u[1, 1], u[1, 2] = c, s
    u[2, 1], u[2, 2] = -s, c
    return u


def w_state(graph: nx.Graph, order: list | None = None) -> NetworkState:
    """The standard, fully permutation-symmetric W_N state
    (1/sqrt(N)) * sum_i |0...1_i...0>, built via a cascade of N-1
    beamsplitter gates along ``order`` (default: the graph's own node
    order; any order of *all* nodes gives the identical final state,
    since W_N is permutation symmetric -- ``order`` only affects the
    circuit, never the resulting state).

    S(A) = H(|A|/N) (binary Shannon entropy, in bits) for any subset A,
    depending only on |A|, not on which specific nodes -- see
    docs/ANALYTICAL_RESULTS.md.
    """
    nodes = list(graph.nodes()) if order is None else list(order)
    n = len(nodes)
    if n < 1:
        raise ValueError("w_state requires at least 1 node")
    state = NetworkState(graph)
    state.apply_node_gate(nodes[0], np.array([[0, 1], [1, 0]], dtype=np.complex128))  # |0>-> |1>
    for k in range(n - 1):
        remaining = n - k  # qubits nodes[k]..nodes[n-1] still in play
        gate = _beamsplitter(remaining)
        state.apply_edge_gate(nodes[k], nodes[k + 1], gate)
    return state
