"""Pre-registered multi-seed replication of Pilot 1 (the <Z_v> proxy),
for the same reason as the Pilot 2 replication: Pilot 1's r=0.945 comes
from 20 (node, step) pairs within a SINGLE seed (42), not 20 independent
seeds -- it has the same "one random realization" limitation Pilot 2 had,
just obscured by the fact that 5 nodes x 4 steps already looks like a
lot of data points.

Pre-registration (fixed before any real-hardware submission, based only
on free classical simulation): seed range 0..19, ring(5), source_node=0,
init_layers=1, n_steps=3, acceptance rule
max_{node,step} |ideal delta Z_v| > 0.15 (chosen well above the
~0.01-0.05 noise floor established by Pilot 1's own noisy rehearsal).
Unlike Pilot 2, where <20% of scanned seeds passed a comparable
threshold, Z_v's signal is strong and common: all 20 seeds in the
pre-registered range pass, so this replication uses seeds 0-19 in full
rather than a filtered subset.

Same two-phase discipline as the other submit_* modules: plan_job()
builds and transpiles without touching the network's submission
endpoint; submit() spends real QPU time and must be called with
confirm=True.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
from qiskit_ibm_runtime import SamplerV2

from entcurv.graphs import ring

from .local_check import node_z_from_counts
from .reference import ideal_trajectory
from .submit_real import get_service, pick_backend
from .translate import TrajectoryPlan, build_circuit

RESULTS_DIR = Path(__file__).resolve().parent.parent / "ibm_quantum_results"

PREREGISTERED_SEEDS = list(range(20))  # 0..19; all pass the pre-registered threshold


def verify_preregistration(seed_range: int = 20, threshold: float = 0.15) -> list[int]:
    """Recomputes the accepted seed list from the stated rule, purely
    classically, to confirm PREREGISTERED_SEEDS matches the rule rather
    than being hand-edited."""
    g = ring(5)
    accepted = []
    for seed in range(seed_range):
        plan = TrajectoryPlan(graph=g, source_node=0, seed=seed, init_layers=1, n_steps=3)
        traj = {(r["step"], r["quenched"]): r for r in ideal_trajectory(plan)}
        maxsig = 0.0
        for step in range(plan.n_steps + 1):
            zc, zq = traj[(step, False)]["z"], traj[(step, True)]["z"]
            for node in g.nodes():
                maxsig = max(maxsig, abs(zq[node] - zc[node]))
        if maxsig > threshold:
            accepted.append(seed)
    return accepted


def plan_job(
    seeds: list[int] = PREREGISTERED_SEEDS,
    ring_size: int = 5,
    init_layers: int = 1,
    n_steps: int = 3,
    shots: int = 2048,
    preferred_backends: list[str] = ("ibm_marrakesh", "ibm_fez", "ibm_kingston"),
):
    service = get_service()
    backend = pick_backend(service, list(preferred_backends))
    pm = generate_preset_pass_manager(optimization_level=3, backend=backend, seed_transpiler=0)

    graph = ring(ring_size)
    labels, circuits, plans = [], [], {}
    for seed in seeds:
        plan = TrajectoryPlan(graph=graph, source_node=0, seed=seed, init_layers=init_layers, n_steps=n_steps)
        plans[seed] = plan
        for step in range(n_steps + 1):
            for quenched in (False, True):
                qc = build_circuit(plan, step, quenched, measure=True)
                labels.append((seed, step, quenched))
                circuits.append(pm.run(qc))

    depths = [c.depth() for c in circuits]
    two_q = [sum(n for name, n in c.count_ops().items() if name in ("cx", "cz", "ecr", "rzz")) for c in circuits]
    total_shots = shots * len(circuits)

    report = {
        "backend": backend.name,
        "pending_jobs": backend.status().pending_jobs,
        "n_seeds": len(seeds),
        "n_circuits": len(circuits),
        "shots_per_circuit": shots,
        "total_shots": total_shots,
        "qubits_per_circuit": ring_size,
        "depth_min": min(depths),
        "depth_max": max(depths),
        "depth_mean": round(float(np.mean(depths)), 1),
        "two_q_gates_mean": round(float(np.mean(two_q)), 1),
    }
    return service, backend, plans, labels, circuits, shots, report


def print_report(report: dict) -> None:
    print("=== Multi-seed Z_v (Pilot 1) real-hardware job plan (NOT submitted yet) ===")
    for k, v in report.items():
        print(f"  {k}: {v}")
    print("  budget note: at ~0.35-0.45 ms/shot (measured from prior jobs), "
          f"{report['total_shots']} shots is roughly "
          f"{report['total_shots']*0.4/1000:.0f}-{report['total_shots']*0.45/1000:.0f} seconds -- an estimate, not a guarantee.")


def submit(confirm: bool, **plan_kwargs):
    if not confirm:
        raise RuntimeError("submit() called without confirm=True -- refusing to spend QPU quota")

    service, backend, plans, labels, circuits, shots, report = plan_job(**plan_kwargs)
    print_report(report)

    sampler = SamplerV2(mode=backend)
    job = sampler.run(circuits, shots=shots)
    print(f"Submitted job_id={job.job_id()} to {backend.name}. Waiting for result...")
    result = job.result()

    RESULTS_DIR.mkdir(exist_ok=True)
    out_path = RESULTS_DIR / f"ibm_z_multiseed_{backend.name}_{job.job_id()}.csv"
    rows = []
    for (seed, step, quenched), pub_result in zip(labels, result):
        counts = pub_result.data.c.get_counts()
        plan = plans[seed]
        n = plan.graph.number_of_nodes()
        traj = {(r["step"], r["quenched"]): r for r in ideal_trajectory(plan)}
        ideal_z = traj[(step, quenched)]["z"]
        for node in plan.graph.nodes():
            z_real = node_z_from_counts(counts, n, node)
            rows.append({
                "seed": seed,
                "step": step,
                "quenched": quenched,
                "node": node,
                "z_ideal": ideal_z[node],
                "z_real_hardware": z_real,
                "abs_error": abs(z_real - ideal_z[node]),
            })

    with open(out_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    errs = [r["abs_error"] for r in rows]
    print(f"Saved {out_path}")
    print(f"mean |Z_real - Z_ideal| = {np.mean(errs):.4f}, max = {np.max(errs):.4f}")
    try:
        usage = job.metrics()["usage"]
        print(f"QPU time charged: {usage.get('qpu_charge_time_seconds')} seconds")
    except Exception as e:
        print(f"(could not fetch usage metrics: {e})")
    return out_path, rows
