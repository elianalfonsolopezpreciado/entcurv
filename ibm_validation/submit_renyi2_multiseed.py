"""Pre-registered multi-seed replication of the Pilot 2 (Renyi-2) hardware
experiment, addressing the single acknowledged gap in the single-seed
pilot: n=4 steps is not enough to report a meaningful effect-size
statistic.

Pre-registration (fixed before any real-hardware submission, based only
on free classical simulation): seed range 0..199, ring(5),
source_node=0, init_layers=1, n_steps=3, acceptance rule
max(|ideal delta purity(t=2)|, |ideal delta purity(t=3)|) > 0.10 (chosen
above the ~0.076-0.09 noise floor established by the noisy_fake_fez
rehearsal in the single-seed pilot). This rule, applied mechanically to
seeds 0..199, accepts exactly 20 seeds:
[3, 4, 7, 12, 39, 40, 48, 52, 55, 59, 61, 96, 98, 107, 129, 156, 162, 168, 192, 199]
Seed 39 (the original Pilot 2 seed) is included because it satisfies this
same rule, not because it was chosen twice.

Same two-phase discipline as submit_renyi2_real.py: plan_job() builds and
transpiles without touching the network's submission endpoint; submit()
spends real QPU time and must be called with confirm=True.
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

PREREGISTERED_SEEDS = [3, 4, 7, 12, 39, 40, 48, 52, 55, 59, 61, 96, 98, 107, 129, 156, 162, 168, 192, 199]


def verify_preregistration(seed_range: int = 200, threshold: float = 0.10) -> list[int]:
    """Recomputes the accepted seed list from the stated rule, purely
    classically, to confirm PREREGISTERED_SEEDS matches the rule rather
    than being hand-edited."""
    g = ring(5)
    accepted = []
    for seed in range(seed_range):
        plan = TrajectoryPlan(graph=g, source_node=0, seed=seed, init_layers=1, n_steps=3)
        ball_nodes = default_ball(plan, r=1)
        sig2 = abs(ideal_purity(plan, 2, True, ball_nodes) - ideal_purity(plan, 2, False, ball_nodes))
        sig3 = abs(ideal_purity(plan, 3, True, ball_nodes) - ideal_purity(plan, 3, False, ball_nodes))
        if max(sig2, sig3) > threshold:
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
    labels, circuits, plans, ball_nodes_by_seed = [], [], {}, {}
    for seed in seeds:
        plan = TrajectoryPlan(graph=graph, source_node=0, seed=seed, init_layers=init_layers, n_steps=n_steps)
        plans[seed] = plan
        ball_nodes = default_ball(plan, r=1)
        ball_nodes_by_seed[seed] = ball_nodes
        for step in range(n_steps + 1):
            for quenched in (False, True):
                qc = build_two_copy_purity_circuit(plan, step, quenched, ball_nodes)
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
        "qubits_per_circuit": 2 * ring_size,
        "depth_min": min(depths),
        "depth_max": max(depths),
        "depth_mean": round(float(np.mean(depths)), 1),
        "two_q_gates_mean": round(float(np.mean(two_q)), 1),
    }
    return service, backend, plans, ball_nodes_by_seed, labels, circuits, shots, report


def print_report(report: dict) -> None:
    print("=== Multi-seed Renyi-2 real-hardware job plan (NOT submitted yet) ===")
    for k, v in report.items():
        print(f"  {k}: {v}")
    print("  budget note: at ~0.35-0.45 ms/shot (measured from Pilot 1/2), "
          f"{report['total_shots']} shots is roughly "
          f"{report['total_shots']*0.4/1000:.0f}-{report['total_shots']*0.45/1000:.0f} seconds -- an estimate, not a guarantee.")


def submit(confirm: bool, **plan_kwargs):
    if not confirm:
        raise RuntimeError("submit() called without confirm=True -- refusing to spend QPU quota")

    service, backend, plans, ball_nodes_by_seed, labels, circuits, shots, report = plan_job(**plan_kwargs)
    print_report(report)

    sampler = SamplerV2(mode=backend)
    job = sampler.run(circuits, shots=shots)
    print(f"Submitted job_id={job.job_id()} to {backend.name}. Waiting for result...")
    result = job.result()

    RESULTS_DIR.mkdir(exist_ok=True)
    out_path = RESULTS_DIR / f"ibm_renyi2_multiseed_{backend.name}_{job.job_id()}.csv"
    rows = []
    for (seed, step, quenched), pub_result in zip(labels, result):
        counts = pub_result.data.c.get_counts()
        ball_nodes = ball_nodes_by_seed[seed]
        plan = plans[seed]
        p_meas = purity_from_counts(counts, len(ball_nodes))
        p_exact = ideal_purity(plan, step, quenched, ball_nodes)
        rows.append({
            "seed": seed,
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
