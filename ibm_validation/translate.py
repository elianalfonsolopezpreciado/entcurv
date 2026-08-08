"""Translates an entcurv control/quenched propagation trajectory into
Qiskit circuits, gate-for-gate identical to what entcurv.dynamics runs
(same RNG streams, same Haar-random unitaries), so the "ideal" reference
and the hardware circuit are provably the same physics.

Qubit-index convention: entcurv graph node ``v`` == Qiskit qubit ``v``
(verified empirically — see project notes). entcurv's ``apply_gate``
treats the first target index as the tensor-product-major axis; Qiskit's
qargs order is little-endian (last qarg is major), so every 2-qubit gate
on entcurv edge ``(a, b)`` must be appended to Qiskit qargs ``[b, a]``
(reversed) for the two circuits to agree exactly. This was confirmed by
comparing statevectors directly (fidelity 1.0) before any of this code
was trusted.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import networkx as nx
import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit.library import UnitaryGate

from entcurv.dynamics import edge_matchings
from entcurv.linalg import haar_random_unitary


@dataclass
class TrajectoryPlan:
    """The exact sequence of gates for a control/quenched pair, generated
    once and shared between the entcurv exact simulation and the Qiskit
    circuit builders so both run *the same* random gates."""

    graph: nx.Graph
    source_node: int
    seed: int
    init_layers: int
    n_steps: int
    init_seed: int = field(init=False)
    quench_seed: int = field(init=False)
    evolve_seed: int = field(init=False)
    init_gates: list[tuple[tuple[int, int], np.ndarray]] = field(init=False)
    quench_gate: np.ndarray = field(init=False)
    step_gates: list[list[tuple[tuple[int, int], np.ndarray]]] = field(init=False)

    def __post_init__(self) -> None:
        master_rng = np.random.default_rng(self.seed)
        self.init_seed, self.quench_seed, self.evolve_seed = (
            int(x) for x in master_rng.integers(0, 2**32 - 1, size=3)
        )

        init_rng = np.random.default_rng(self.init_seed)
        edges = list(self.graph.edges())
        self.init_gates = []
        for _ in range(self.init_layers):
            for a, b in edges:
                u = haar_random_unitary(4, init_rng)
                self.init_gates.append(((a, b), u))

        quench_rng = np.random.default_rng(self.quench_seed)
        self.quench_gate = haar_random_unitary(2, quench_rng)

        evolve_rng = np.random.default_rng(self.evolve_seed)
        color_classes = edge_matchings(self.graph)
        num_colors = len(color_classes)
        self.step_gates = []
        for step in range(self.n_steps):
            step_edges = color_classes[step % num_colors]
            layer = []
            for a, b in step_edges:
                u = haar_random_unitary(4, evolve_rng)
                layer.append(((a, b), u))
            self.step_gates.append(layer)


def _append_edge_gate(qc: QuantumCircuit, edge: tuple[int, int], u: np.ndarray) -> None:
    a, b = edge
    qc.append(UnitaryGate(u), [b, a])


def build_circuit(
    plan: TrajectoryPlan, upto_step: int, quenched: bool, measure: bool = True
) -> QuantumCircuit:
    """Build the circuit for either trajectory, evolved through
    ``upto_step`` brickwork layers (0 <= upto_step <= plan.n_steps)."""
    n = plan.graph.number_of_nodes()
    qc = QuantumCircuit(n, n, name=f"{'quench' if quenched else 'control'}_t{upto_step}")

    for edge, u in plan.init_gates:
        _append_edge_gate(qc, edge, u)

    if quenched:
        qc.append(UnitaryGate(plan.quench_gate), [plan.source_node])

    for step in range(upto_step):
        for edge, u in plan.step_gates[step]:
            _append_edge_gate(qc, edge, u)

    if measure:
        qc.measure(range(n), range(n))
    return qc


def build_all_circuits(plan: TrajectoryPlan) -> dict[str, QuantumCircuit]:
    """One circuit per (trajectory, step) pair, step in 0..n_steps."""
    circuits = {}
    for step in range(plan.n_steps + 1):
        circuits[f"control_t{step}"] = build_circuit(plan, step, quenched=False)
        circuits[f"quench_t{step}"] = build_circuit(plan, step, quenched=True)
    return circuits
