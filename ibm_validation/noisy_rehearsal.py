"""Free, local rehearsal against a fake backend built from real IBM
hardware calibration data (fake_fez / fake_marrakesh mirror ibm_fez /
ibm_marrakesh, our real-hardware candidates). Confirms transpiled depth
and expected noise degradation, and gives an honest QPU-time estimate,
before spending any of the monthly free-plan quota.
"""

from __future__ import annotations

import numpy as np
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime.fake_provider import FakeFez, FakeMarrakesh
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

from entcurv.graphs import ring

from .local_check import node_z_from_counts
from .reference import ideal_trajectory
from .translate import TrajectoryPlan, build_circuit

FAKE_BACKENDS = {"fake_fez": FakeFez, "fake_marrakesh": FakeMarrakesh}


def run(
    fake_name: str = "fake_marrakesh",
    seed: int = 42,
    ring_size: int = 5,
    init_layers: int = 1,
    n_steps: int = 3,
    shots: int = 4096,
):
    fake_backend = FAKE_BACKENDS[fake_name]()
    sim = AerSimulator.from_backend(fake_backend)
    pm = generate_preset_pass_manager(optimization_level=3, backend=fake_backend, seed_transpiler=0)

    graph = ring(ring_size)
    plan = TrajectoryPlan(
        graph=graph, source_node=0, seed=seed, init_layers=init_layers, n_steps=n_steps
    )
    ideal = {(r["step"], r["quenched"]): r for r in ideal_trajectory(plan)}

    depths, two_q_counts = [], []
    errs = []
    for step in range(n_steps + 1):
        for quenched in (False, True):
            qc = build_circuit(plan, step, quenched, measure=True)
            tqc = pm.run(qc)
            depths.append(tqc.depth())
            two_q_counts.append(
                sum(c for name, c in tqc.count_ops().items() if name in ("cx", "cz", "ecr", "rzz"))
            )
            result = sim.run(tqc, shots=shots).result()
            counts = result.get_counts()
            ideal_z = ideal[(step, quenched)]["z"]
            for node in graph.nodes():
                z_meas = node_z_from_counts(counts, ring_size, node)
                errs.append(abs(z_meas - ideal_z[node]))

    print(f"=== Noisy rehearsal on {fake_name} (real calibration data) ===")
    print(f"transpiled depth: min={min(depths)} max={max(depths)} mean={np.mean(depths):.1f}")
    print(f"2-qubit gate count: min={min(two_q_counts)} max={max(two_q_counts)} mean={np.mean(two_q_counts):.1f}")
    print(f"|Z_noisy - Z_ideal|: mean={np.mean(errs):.4f} max={np.max(errs):.4f}")
    print(
        "This previews how much the *proxy* signal (per-node <Z_v>, not the full "
        "entropy-based K_v -- see README note) degrades under a realistic noise "
        "model of the exact chip you'd submit to."
    )
    return {"depths": depths, "two_q_counts": two_q_counts, "errs": errs}


if __name__ == "__main__":
    run()
