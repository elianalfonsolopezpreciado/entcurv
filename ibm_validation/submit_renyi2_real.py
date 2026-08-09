"""Submits the v2 Renyi-2 two-copy purity protocol to real IBM Quantum
hardware. Same two-phase discipline as submit_real.py: plan_job() builds
and transpiles without touching the network's job-submission endpoint;
submit() actually runs it and must be called with confirm=True.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
from qiskit_ibm_runtime import SamplerV2

from entcurv.graphs import ring

from .renyi2 import build_two_copy_purity_circuit, default_ball, ideal_purity, purity_from_counts, renyi2_entropy_from_purity
from .submit_real import get_service, pick_backend
from .translate import TrajectoryPlan

RESULTS_DIR = Path(__file__).resolve().parent.parent / "ibm_quantum_results"


def plan_job(
    seed: int = 39,
    ring_size: int = 5,
    init_layers: int = 1,
    n_steps: int = 3,
    shots: int = 4096,
    preferred_backends: list[str] = ("ibm_marrakesh", "ibm_fez", "ibm_kingston"),
):
    service = get_service()
    backend = pick_backend(service, list(preferred_backends))
    pm = generate_preset_pass_manager(optimization_level=3, backend=backend, seed_transpiler=0)

    graph = ring(ring_size)
    plan = TrajectoryPlan(graph=graph, source_node=0, seed=seed, init_layers=init_layers, n_steps=n_steps)
    ball_nodes = default_ball(plan, r=1)

    labels, circuits = [], []
    for step in range(n_steps + 1):
        for quenched in (False, True):
            qc = build_two_copy_purity_circuit(plan, step, quenched, ball_nodes)
            labels.append((step, quenched))
            circuits.append(pm.run(qc))

    depths = [c.depth() for c in circuits]
    two_q = [sum(n for name, n in c.count_ops().items() if name in ("cx", "cz", "ecr", "rzz")) for c in circuits]
    total_shots = shots * len(circuits)

    pc = ideal_purity(plan, 2, False, ball_nodes)
    pq = ideal_purity(plan, 2, True, ball_nodes)

    report = {
        "backend": backend.name,
        "pending_jobs": backend.status().pending_jobs,
        "n_circuits": len(circuits),
        "shots_per_circuit": shots,
        "total_shots": total_shots,
        "qubits_per_circuit": 2 * ring_size,
        "depth_min": min(depths),
        "depth_max": max(depths),
        "depth_mean": round(float(np.mean(depths)), 1),
        "two_q_gates_mean": round(float(np.mean(two_q)), 1),
        "expected_ideal_delta_purity_at_step2-3": round(abs(pc - pq), 4),
        "ball_nodes": ball_nodes,
    }
    return service, backend, plan, ball_nodes, labels, circuits, shots, report


def print_report(report: dict) -> None:
    print("=== Renyi-2 real-hardware job plan (NOT submitted yet) ===")
    for k, v in report.items():
        print(f"  {k}: {v}")
    print("  budget note: uses remaining free-plan QPU-minutes (10/month total). "
          "v1's similarly-sized job cost 7s; this job has roughly double the depth "
          "(two copies), so expect on the order of low tens of seconds -- an estimate, not a guarantee.")


def submit(confirm: bool, **plan_kwargs):
    if not confirm:
        raise RuntimeError("submit() called without confirm=True -- refusing to spend QPU quota")

    service, backend, plan, ball_nodes, labels, circuits, shots, report = plan_job(**plan_kwargs)
    print_report(report)

    sampler = SamplerV2(mode=backend)
    job = sampler.run(circuits, shots=shots)
    print(f"Submitted job_id={job.job_id()} to {backend.name}. Waiting for result...")
    result = job.result()

    RESULTS_DIR.mkdir(exist_ok=True)
    out_path = RESULTS_DIR / f"ibm_renyi2_{backend.name}_{job.job_id()}.csv"
    rows = []
    for (step, quenched), pub_result in zip(labels, result):
        counts = pub_result.data.c.get_counts()
        p_meas = purity_from_counts(counts, len(ball_nodes))
        p_exact = ideal_purity(plan, step, quenched, ball_nodes)
        rows.append({
            "step": step,
            "quenched": quenched,
            "purity_ideal": p_exact,
            "purity_real_hardware": p_meas,
            "abs_error": abs(p_meas - p_exact),
            "s2_ideal": renyi2_entropy_from_purity(p_exact),
            "s2_real_hardware": renyi2_entropy_from_purity(p_meas),
        })

    with open(out_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    errs = [r["abs_error"] for r in rows]
    print(f"Saved {out_path}")
    print(f"mean |purity_real - purity_ideal| = {np.mean(errs):.4f}, max = {np.max(errs):.4f}")
    try:
        usage = job.metrics()["usage"]
        print(f"QPU time charged: {usage.get('qpu_charge_time_seconds')} seconds")
    except Exception as e:
        print(f"(could not fetch usage metrics: {e})")
    return out_path, rows
