"""Free noisy rehearsal of the v2 Renyi-2 protocol against a fake backend
built from real calibration data, mirroring noisy_rehearsal.py."""

from __future__ import annotations

import numpy as np
from qiskit_aer import AerSimulator
from qiskit_ibm_runtime.fake_provider import FakeFez, FakeMarrakesh
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

from entcurv.graphs import ring

from .renyi2 import build_two_copy_purity_circuit, default_ball, ideal_purity, purity_from_counts
from .translate import TrajectoryPlan

FAKE_BACKENDS = {"fake_fez": FakeFez, "fake_marrakesh": FakeMarrakesh}


def run(fake_name: str = "fake_marrakesh", seed: int = 39, ring_size: int = 5,
        init_layers: int = 1, n_steps: int = 3, shots: int = 4096):
    fake_backend = FAKE_BACKENDS[fake_name]()
    sim = AerSimulator.from_backend(fake_backend)
    pm = generate_preset_pass_manager(optimization_level=3, backend=fake_backend, seed_transpiler=0)

    graph = ring(ring_size)
    plan = TrajectoryPlan(graph=graph, source_node=0, seed=seed, init_layers=init_layers, n_steps=n_steps)
    ball_nodes = default_ball(plan, r=1)

    depths, two_q_counts, errs = [], [], []
    for step in range(n_steps + 1):
        for quenched in (False, True):
            qc = build_two_copy_purity_circuit(plan, step, quenched, ball_nodes)
            tqc = pm.run(qc)
            depths.append(tqc.depth())
            two_q_counts.append(sum(c for name, c in tqc.count_ops().items() if name in ("cx", "cz", "ecr", "rzz")))
            counts = sim.run(tqc, shots=shots).result().get_counts()
            p_meas = purity_from_counts(counts, len(ball_nodes))
            p_exact = ideal_purity(plan, step, quenched, ball_nodes)
            errs.append(abs(p_meas - p_exact))

    print(f"=== Renyi-2 noisy rehearsal on {fake_name} ===")
    print(f"transpiled depth: min={min(depths)} max={max(depths)} mean={np.mean(depths):.1f}")
    print(f"2-qubit gate count: min={min(two_q_counts)} max={max(two_q_counts)} mean={np.mean(two_q_counts):.1f}")
    print(f"|purity_noisy - purity_ideal|: mean={np.mean(errs):.4f} max={np.max(errs):.4f}")

    pc = ideal_purity(plan, 2, False, ball_nodes)
    pq = ideal_purity(plan, 2, True, ball_nodes)
    print(f"\nexpected signal (ideal |delta purity| at step 2-3): {abs(pc-pq):.4f}")
    print(f"expected noise floor (mean device error): {np.mean(errs):.4f}")
    print(f"signal / noise ratio: {abs(pc-pq)/np.mean(errs):.2f}x")
    return {"depths": depths, "two_q_counts": two_q_counts, "errs": errs}


if __name__ == "__main__":
    run()
