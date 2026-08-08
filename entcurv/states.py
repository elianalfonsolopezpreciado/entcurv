"""Quantum states living on the nodes of a graph.

One qubit is placed at every graph node. Entanglement structure is induced
by applying local unitary gates along the graph's edges, so the network
topology directly shapes which qubits get entangled with which -- the
"tensor network" in this toy model is the record of which local gates were
applied along which edges, not a variable-bond-dimension MPS/PEPS
contraction (see README for why exact statevectors were chosen given
CPU-only hardware).
"""

from __future__ import annotations

import copy

import networkx as nx
import numpy as np

from .linalg import apply_gate, haar_random_unitary, zero_state

MAX_NETWORK_QUBITS = 18  # 2**18 complex128 vector ~ 4.2 GB memory ceiling


class NetworkState:
    def __init__(self, graph: nx.Graph):
        self.graph = graph
        self.nodes = list(graph.nodes())
        self.index = {v: i for i, v in enumerate(self.nodes)}
        self.n = len(self.nodes)
        if self.n > MAX_NETWORK_QUBITS:
            raise ValueError(
                f"network has {self.n} nodes > MAX_NETWORK_QUBITS={MAX_NETWORK_QUBITS}"
            )
        self.psi = zero_state(self.n)

    def copy(self) -> "NetworkState":
        clone = copy.copy(self)
        clone.psi = self.psi.copy()
        return clone

    def apply_node_gate(self, node, u: np.ndarray) -> None:
        self.psi = apply_gate(self.psi, self.n, [self.index[node]], u)

    def apply_edge_gate(self, u_node, v_node, u: np.ndarray) -> None:
        self.psi = apply_gate(self.psi, self.n, [self.index[u_node], self.index[v_node]], u)

    def entangle_along_edges(self, rng: np.random.Generator, layers: int = 1) -> None:
        """Apply ``layers`` rounds of Haar-random 2-qubit gates, one per
        graph edge, building up entanglement that follows the graph
        topology."""
        edges = list(self.graph.edges())
        for _ in range(layers):
            for a, b in edges:
                u = haar_random_unitary(4, rng)
                self.apply_edge_gate(a, b, u)

    def random_local_rotation(self, node, rng: np.random.Generator) -> np.ndarray:
        u = haar_random_unitary(2, rng)
        self.apply_node_gate(node, u)
        return u
