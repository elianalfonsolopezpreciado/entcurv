"""Free, local-only rehearsal: proves the Qiskit translation is exact
(statevector fidelity) and that count-parsing correctly recovers <Z_v>
before a single shot is ever sent to real IBM hardware. Run this and read
the printed report; it should show near-zero error everywhere.
"""

from __future__ import annotations

import numpy as np
from qiskit.quantum_info import Statevector
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel

from entcurv.graphs import ring

from .reference import ideal_trajectory
from .translate import TrajectoryPlan, build_circuit


def node_z_from_counts(counts: dict[str, int], n: int, node: int) -> float:
    total = sum(counts.values())
    p0 = 0
    for bitstring, c in counts.items():
        bit = bitstring[n - 1 - node]
        if bit == "0":
            p0 += c
    return 2 * (p0 / total) - 1


def run(seed: int = 42, ring_size: int = 5, init_layers: int = 1, n_steps: int = 3, shots: int = 4096):
    graph = ring(ring_size)
    plan = TrajectoryPlan(
        graph=graph, source_node=0, seed=seed, init_layers=init_layers, n_steps=n_steps
    )
    ideal = {(r["step"], r["quenched"]): r for r in ideal_trajectory(plan)}

    print(f"=== Statevector-exact check (Qiskit vs entcurv, {ring_size}-qubit ring) ===")
    max_sv_err = 0.0
    for step in range(n_steps + 1):
        for quenched in (False, True):
            qc = build_circuit(plan, step, quenched, measure=False)
            sv = Statevector.from_instruction(qc)
            ideal_z = ideal[(step, quenched)]["z"]
            for node in graph.nodes():
                p0, p1 = sv.probabilities([node])
                z_qiskit = p0 - p1
                err = abs(z_qiskit - ideal_z[node])
                max_sv_err = max(max_sv_err, err)
    print(f"max |Z_qiskit - Z_entcurv| over all nodes/steps/trajectories: {max_sv_err:.2e}")
    assert max_sv_err < 1e-9, "translation is WRONG -- do not proceed to hardware"
    print("PASS: gate translation is exact.\n")

    print(f"=== Shot-noise sampling check (AerSimulator, {shots} shots) ===")
    backend = AerSimulator()
    max_shot_err = 0.0
    for step in range(n_steps + 1):
        for quenched in (False, True):
            qc = build_circuit(plan, step, quenched, measure=True)
            tqc = backend.run(qc, shots=shots).result()
            counts = tqc.get_counts()
            ideal_z = ideal[(step, quenched)]["z"]
            for node in graph.nodes():
                z_meas = node_z_from_counts(counts, ring_size, node)
                err = abs(z_meas - ideal_z[node])
                max_shot_err = max(max_shot_err, err)
    expected_scale = 3 / np.sqrt(shots)  # ~3 sigma budget for a binomial proportion
    print(f"max |Z_measured - Z_entcurv| over all nodes/steps/trajectories: {max_shot_err:.4f}")
    print(f"(expected shot-noise scale ~{expected_scale:.4f} at {shots} shots)")
    assert max_shot_err < expected_scale * 2, "counts parsing looks WRONG -- do not proceed to hardware"
    print("PASS: count parsing recovers <Z_v> within shot noise.\n")

    print("=== Ideal K_v propagation front (for context, computed exactly by entcurv) ===")
    for step in range(n_steps + 1):
        kc = ideal[(step, False)]["k"]
        kq = ideal[(step, True)]["k"]
        deltas = {v: abs(kq[v] - kc[v]) for v in kc if v in kq}
        print(f"  step {step}: delta_K per node = {[round(deltas[v], 4) for v in sorted(deltas)]}")


if __name__ == "__main__":
    run()
