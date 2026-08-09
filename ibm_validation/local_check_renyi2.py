"""Free, local pre-hardware verification for the v2 Renyi-2 protocol,
mirroring local_check.py's discipline: exact-statevector-level check
(many shots, noiseless) against entcurv's own classical purity, before
this is trusted for a real job. See docs/RENYI2_PROTOCOL.md.
"""

from __future__ import annotations

import numpy as np
from qiskit_aer import AerSimulator

from entcurv.graphs import ring

from .renyi2 import build_two_copy_purity_circuit, default_ball, ideal_purity, purity_from_counts
from .translate import TrajectoryPlan


def run(seed: int = 39, ring_size: int = 5, init_layers: int = 1, n_steps: int = 3, shots: int = 100_000):
    graph = ring(ring_size)
    plan = TrajectoryPlan(graph=graph, source_node=0, seed=seed, init_layers=init_layers, n_steps=n_steps)
    ball_nodes = default_ball(plan, r=1)
    print(f"ball (radius-1 around node {plan.source_node}): {ball_nodes}")

    sim = AerSimulator()
    max_err = 0.0
    print(f"=== Two-copy purity protocol vs. exact classical Tr(rho_A^2), {shots} shots each ===")
    for step in range(n_steps + 1):
        for quenched in (False, True):
            qc = build_two_copy_purity_circuit(plan, step, quenched, ball_nodes)
            counts = sim.run(qc, shots=shots).result().get_counts()
            p_meas = purity_from_counts(counts, len(ball_nodes))
            p_exact = ideal_purity(plan, step, quenched, ball_nodes)
            err = abs(p_meas - p_exact)
            max_err = max(max_err, err)
            print(f"  step={step} quenched={quenched}: measured={p_meas:.4f} exact={p_exact:.4f} err={err:.4f}")

    expected_scale = 3 / np.sqrt(shots)
    print(f"\nmax error: {max_err:.4f} (expected shot-noise scale ~{expected_scale:.4f} at {shots} shots)")
    assert max_err < expected_scale * 3, "renyi2 protocol looks WRONG -- do not proceed to hardware"
    print("PASS: two-copy purity protocol matches exact classical computation within shot noise.")

    pc0 = ideal_purity(plan, 0, False, ball_nodes)
    print(f"\nsanity check (zero-immediate-effect invariant): quench must not change purity at step 0")
    pq0 = ideal_purity(plan, 0, True, ball_nodes)
    assert abs(pc0 - pq0) < 1e-9
    print(f"  control={pc0:.10f} quenched={pq0:.10f}  PASS")


if __name__ == "__main__":
    run()
