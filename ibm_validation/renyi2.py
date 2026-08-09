"""Real Renyi-2 entropy measurement on hardware, replacing v1's <Z_v>
proxy with an actual entropy-based quantity.

Protocol: the two-copy destructive SWAP test (Ekert, Alves, Oi,
Horodecki, Horodecki, Kwek & Zurek, "Direct Estimation of Linear and
Nonlinear Functionals of a Quantum State," Phys. Rev. Lett. 88, 217901
(2002); the same two-copies-plus-beamsplitter-measurement idea used
experimentally by Islam et al., "Measuring entanglement entropy in a
quantum many-body system," Nature 528, 77 (2015), to measure Renyi-2
entropy of a subregion of a larger system -- exactly our use case).

Given two independent copies of a state prepared on disjoint qubit
registers, applying CNOT(copy1_i -> copy2_i) then H(copy1_i) for each
qubit pair i in a chosen region A, then measuring every qubit in A on
both copies in the computational basis, gives outcome bits (x_i, y_i)
per pair, and

    Tr(rho_A^2) = E[ (-1)^{sum_i x_i * y_i} ]

(a parity-of-AND estimator over shots). This was verified against exact
`partial_trace`-based purities on a noiseless simulator (a maximally
mixed single qubit from a Bell pair, and a 2-qubit reduced state of a
4-qubit GHZ state) before being trusted here -- see
docs/RENYI2_PROTOCOL.md for the derivation and verification data.

Only the region A (a "ball") needs to be touched by the SWAP-test gates
and measured; the rest of each copy is prepared identically but never
touched again, which is what makes the estimator equal Tr(rho_A^2) for
the *reduced* state on A rather than requiring A to be the whole system
(a standard identity: Tr[SWAP_A (rho_1 tensor rho_2)] = Tr[rho_{A,1} rho_{A,2}]
for the untouched/unswapped qubits traced out on each side).
"""

from __future__ import annotations

import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit.library import UnitaryGate

from entcurv.curvature import ball
from entcurv.linalg import reduced_density_matrix

from .reference import build_state
from .translate import TrajectoryPlan, _append_edge_gate


def build_two_copy_purity_circuit(
    plan: TrajectoryPlan, upto_step: int, quenched: bool, ball_nodes: list[int]
) -> QuantumCircuit:
    """A 2N-qubit circuit: copy1 on qubits [0, N), copy2 on qubits
    [N, 2N), each independently driven by the identical captured gate
    sequence (same as translate.build_circuit), followed by a destructive
    SWAP test on `ball_nodes` only. Measures only the 2*len(ball_nodes)
    ball qubits (into a classical register of that size, copy1 bits
    first, then copy2 bits)."""
    n = plan.graph.number_of_nodes()

    def replay(qc: QuantumCircuit, offset: int) -> None:
        for edge, u in plan.init_gates:
            a, b = edge
            qc.append(UnitaryGate(u), [offset + b, offset + a])
        if quenched:
            qc.append(UnitaryGate(plan.quench_gate), [offset + plan.source_node])
        for step in range(upto_step):
            for edge, u in plan.step_gates[step]:
                a, b = edge
                qc.append(UnitaryGate(u), [offset + b, offset + a])

    qc = QuantumCircuit(2 * n, 2 * len(ball_nodes), name=f"renyi2_{'quench' if quenched else 'control'}_t{upto_step}")
    replay(qc, 0)
    replay(qc, n)

    for i, v in enumerate(ball_nodes):
        qc.cx(v, n + v)
        qc.h(v)

    for i, v in enumerate(ball_nodes):
        qc.measure(v, i)
        qc.measure(n + v, len(ball_nodes) + i)

    return qc


def purity_from_counts(counts: dict[str, int], ball_size: int) -> float:
    total = sum(counts.values())
    acc = 0.0
    for bitstring, c in counts.items():
        bits = bitstring[::-1]  # clbit i is bits[i]
        x = [int(bits[i]) for i in range(ball_size)]
        y = [int(bits[ball_size + i]) for i in range(ball_size)]
        parity = sum(a * b for a, b in zip(x, y)) % 2
        acc += c * ((-1) ** parity)
    return acc / total


def renyi2_entropy_from_purity(purity: float) -> float:
    purity = max(purity, 1e-12)  # guard against shot-noise pushing a near-zero purity negative
    return -np.log2(purity)


def ideal_purity(plan: TrajectoryPlan, upto_step: int, quenched: bool, ball_nodes: list[int]) -> float:
    """Exact Tr(rho_A^2), computed classically via entcurv's own exact
    partial trace -- the ground truth the hardware estimate is compared
    against."""
    state = build_state(plan, upto_step, quenched)
    idx = [state.index[v] for v in ball_nodes]
    rho = reduced_density_matrix(state.psi, state.n, idx)
    eigvals = np.linalg.eigvalsh(rho).real
    return float(np.sum(eigvals**2))


def default_ball(plan: TrajectoryPlan, r: int = 1) -> list[int]:
    return sorted(ball(plan.graph, plan.source_node, r))
