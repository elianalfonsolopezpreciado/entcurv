"""Entanglement entropy and mutual information for regions of a NetworkState."""

from __future__ import annotations

import numpy as np

from .linalg import reduced_density_matrix

_EIGVAL_FLOOR = 1e-12


def von_neumann_entropy(rho: np.ndarray, base: float = 2.0) -> float:
    eigvals = np.linalg.eigvalsh(rho).real
    eigvals = eigvals[eigvals > _EIGVAL_FLOOR]
    if eigvals.size == 0:
        return 0.0
    ent = -np.sum(eigvals * np.log(eigvals))
    return float(ent / np.log(base))


def entropy_of_subset(state, nodes) -> float:
    """von Neumann entropy of the reduced state on ``nodes`` (a graph-node
    iterable) for a :class:`entcurv.states.NetworkState`."""
    idx = [state.index[v] for v in nodes]
    if len(idx) == 0 or len(idx) == state.n:
        return 0.0  # empty region or the whole pure state: zero entropy
    rho = reduced_density_matrix(state.psi, state.n, idx)
    return von_neumann_entropy(rho)


def mutual_information(state, nodes_a, nodes_b) -> float:
    """Quantum mutual information I(A:B) = S(A) + S(B) - S(A u B) for two
    disjoint node sets."""
    a = set(nodes_a)
    b = set(nodes_b)
    if a & b:
        raise ValueError("regions A and B must be disjoint")
    s_a = entropy_of_subset(state, a)
    s_b = entropy_of_subset(state, b)
    s_ab = entropy_of_subset(state, a | b)
    return s_a + s_b - s_ab
