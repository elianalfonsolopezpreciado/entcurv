"""Exact (free, local, CPU) reference trajectory computed directly from a
TrajectoryPlan -- replaying the *exact same* captured gates that get
translated into Qiskit circuits, rather than re-deriving them independently
from entcurv.dynamics.propagation_experiment. This removes any risk of the
"ideal" reference silently drifting from what the hardware actually runs.
"""

from __future__ import annotations

import numpy as np

from entcurv.curvature import curvature_map
from entcurv.states import NetworkState

from .translate import TrajectoryPlan


def z_expectations(state: NetworkState) -> dict[int, float]:
    n = state.n
    probs = np.abs(state.psi) ** 2
    cube = probs.reshape([2] * n)
    out = {}
    for node in state.nodes:
        axis = state.index[node]
        p0 = cube.sum(axis=tuple(i for i in range(n) if i != axis)).reshape(2)[0]
        out[node] = float(2 * p0 - 1)  # <Z> = p(0) - p(1) = 2 p(0) - 1
    return out


def build_state(plan: TrajectoryPlan, upto_step: int, quenched: bool) -> NetworkState:
    state = NetworkState(plan.graph)
    for (a, b), u in plan.init_gates:
        state.apply_edge_gate(a, b, u)
    if quenched:
        state.apply_node_gate(plan.source_node, plan.quench_gate)
    for step in range(upto_step):
        for (a, b), u in plan.step_gates[step]:
            state.apply_edge_gate(a, b, u)
    return state


def ideal_trajectory(plan: TrajectoryPlan, curvature_radius: int = 1) -> list[dict]:
    """Returns one record per (step, trajectory) with node->Z and node->K_v
    maps, computed exactly."""
    records = []
    for step in range(plan.n_steps + 1):
        for quenched in (False, True):
            state = build_state(plan, step, quenched)
            records.append(
                {
                    "step": step,
                    "quenched": quenched,
                    "z": z_expectations(state),
                    "k": curvature_map(state, r=curvature_radius),
                }
            )
    return records
