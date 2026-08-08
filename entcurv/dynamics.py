"""Perturbation dynamics: local quenches, brickwork evolution, and a
paired control/quenched propagation experiment.

Key physical subtlety this module is built around: a unitary applied
entirely within a region does not change the eigenvalues of that region's
reduced density matrix (unitary conjugation preserves spectrum), so a
single local single-qubit "quench" gate applied at a node has *zero*
immediate effect on any entanglement entropy or K_v. The perturbation only
becomes visible in K_v once subsequent entangling gates (the brickwork
evolution) spread it into the surrounding region. That is the mechanism
this module measures: not "K_v jumps at t=0" but "K_v(t) for the quenched
trajectory diverges from an identically-seeded, unquenched control
trajectory as entangling layers accumulate."
"""

from __future__ import annotations

import networkx as nx
import numpy as np

from .curvature import curvature_map
from .linalg import haar_random_unitary
from .states import NetworkState


def local_quench(state: NetworkState, node, rng: np.random.Generator) -> None:
    state.random_local_rotation(node, rng)


def edge_matchings(graph: nx.Graph) -> list[list[tuple]]:
    """Partition the graph's edges into matchings (vertex-disjoint edge
    sets) via greedy edge coloring.

    This is what makes "one evolution step" causally meaningful: gates
    within a single matching act on disjoint qubits, so they commute and
    can genuinely be thought of as simultaneous. Looping *all* edges of a
    graph per step instead (in arbitrary iteration order) would let a
    signal hop through several edges within one nominal "layer" whenever
    consecutive edges in that order share a qubit, which silently breaks
    any attempt to read off a propagation speed or compare to a
    Lieb-Robinson-style lightcone.
    """
    line_graph = nx.line_graph(graph)
    coloring = nx.algorithms.coloring.greedy_color(line_graph, strategy="largest_first")
    color_to_edges: dict[int, list[tuple]] = {}
    for edge, color in coloring.items():
        color_to_edges.setdefault(color, []).append(edge)
    return [color_to_edges[c] for c in sorted(color_to_edges)]


def brickwork_layer(state: NetworkState, rng: np.random.Generator, edges) -> None:
    """Apply Haar-random 2-qubit gates on a vertex-disjoint set of edges
    (a matching, see :func:`edge_matchings`) -- i.e. one causal step."""
    for a, b in edges:
        u = haar_random_unitary(4, rng)
        state.apply_edge_gate(a, b, u)


def propagation_experiment(
    graph: nx.Graph,
    source_node,
    seed: int,
    init_layers: int = 2,
    n_steps: int = 6,
    curvature_radius: int = 1,
) -> list[dict]:
    """Run a paired control/quenched trajectory and measure how a local
    perturbation at ``source_node`` shows up in K_v over time, as a
    function of graph distance from the source.

    Both trajectories start from the same initial entangled state and are
    driven by the exact same sequence of random brickwork gates (drawn
    from a shared RNG stream) -- the only difference between them is the
    single local rotation applied to the quenched copy at t=0. That keeps
    the comparison a controlled one rather than comparing against
    "no dynamics at all".

    Each step applies one matching (color class, see :func:`edge_matchings`)
    of edges, cycling through all color classes round-robin, so a signal
    can move at most one graph hop per step -- this is what makes
    "distance vs. step" a meaningful proxy for a propagation speed /
    lightcone rather than an artifact of edge-iteration order.

    Returns a flat list of records: {step, node, distance, delta_K}.
    """
    master_rng = np.random.default_rng(seed)
    init_seed, quench_seed, evolve_seed = master_rng.integers(0, 2**32 - 1, size=3)

    base = NetworkState(graph)
    base.entangle_along_edges(np.random.default_rng(init_seed), layers=init_layers)

    control = base.copy()
    quenched = base.copy()
    local_quench(quenched, source_node, np.random.default_rng(quench_seed))

    dist = nx.single_source_shortest_path_length(graph, source_node)
    color_classes = edge_matchings(graph)
    num_colors = len(color_classes)

    records: list[dict] = []
    evolve_rng_control = np.random.default_rng(evolve_seed)
    evolve_rng_quenched = np.random.default_rng(evolve_seed)  # identical stream

    for step in range(n_steps + 1):
        if step > 0:
            edges = color_classes[(step - 1) % num_colors]
            brickwork_layer(control, evolve_rng_control, edges)
            brickwork_layer(quenched, evolve_rng_quenched, edges)

        k_control = curvature_map(control, r=curvature_radius)
        k_quenched = curvature_map(quenched, r=curvature_radius)

        for v in k_control:
            if v not in k_quenched:
                continue
            records.append(
                {
                    "step": step,
                    "node": v,
                    "distance": dist.get(v),
                    "delta_K": abs(k_quenched[v] - k_control[v]),
                }
            )
    return records
