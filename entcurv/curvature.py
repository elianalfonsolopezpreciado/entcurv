"""Entropic curvature: a discrete second difference of ball entropies.

Definition
----------
For a node v and radius r, let B_v(r) be the set of nodes within graph
distance r of v, and S(B_v(r)) the entanglement entropy of that region.
The entropic curvature at v (evaluated at radius r) is

    K_v(r) = S(B_v(r+1)) - 2 * S(B_v(r)) + S(B_v(r-1))

the discrete analogue of a radial second derivative of entropy. This is a
*definition of an effective, entanglement-induced quantity* on the graph --
not a claim that it equals any curvature of physical spacetime. See
README.md for the reasoning and its limitations (finite-size / boundary
effects when a ball saturates the whole graph).
"""

from __future__ import annotations

import networkx as nx

from .entropy import entropy_of_subset
from .linalg import MAX_SUBSYSTEM_QUBITS


def ball(graph: nx.Graph, v, r: int) -> set:
    if r < 0:
        return set()
    dist = nx.single_source_shortest_path_length(graph, v, cutoff=r)
    return set(dist.keys())


def ball_entropy_profile(state, v, r_max: int) -> list[float]:
    """S(B_v(r)) for r = 0..r_max."""
    profile = []
    for r in range(r_max + 1):
        region = ball(state.graph, v, r)
        if len(region) > MAX_SUBSYSTEM_QUBITS:
            raise ValueError(
                f"ball of radius {r} around {v} has {len(region)} qubits "
                f"> MAX_SUBSYSTEM_QUBITS={MAX_SUBSYSTEM_QUBITS}"
            )
        profile.append(entropy_of_subset(state, region))
    return profile


def entropic_curvature(state, v, r: int = 1) -> float:
    """K_v at radius r; requires r >= 1."""
    if r < 1:
        raise ValueError("r must be >= 1 (need S at r-1, r, r+1)")
    profile = ball_entropy_profile(state, v, r + 1)
    s_minus, s_mid, s_plus = profile[r - 1], profile[r], profile[r + 1]
    return s_plus - 2 * s_mid + s_minus


def curvature_map(state, r: int = 1) -> dict:
    """K_v at radius r for every node whose ball radius (r+1) fits within
    MAX_SUBSYSTEM_QUBITS; nodes that don't fit are simply omitted."""
    result = {}
    for v in state.graph.nodes():
        region = ball(state.graph, v, r + 1)
        if len(region) > MAX_SUBSYSTEM_QUBITS:
            continue
        result[v] = entropic_curvature(state, v, r)
    return result
