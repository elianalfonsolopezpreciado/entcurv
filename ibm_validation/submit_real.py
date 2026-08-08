"""Submits the (already locally-verified) control/quenched trajectory
circuits to a real IBM Quantum backend, as ONE batched Sampler job to
minimize overhead against the free-plan's 10 QPU-minutes/month budget.

Two-phase by design: `plan_job()` builds and transpiles circuits and
prints a cost estimate without touching the network's job-submission
endpoint; `submit()` actually runs it and must be called with
confirm=True. This file is never invoked with real submission on import.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2

from entcurv.graphs import ring

from .config import get_ibm_token
from .local_check import node_z_from_counts
from .reference import ideal_trajectory
from .translate import TrajectoryPlan, build_circuit

RESULTS_DIR = Path(__file__).resolve().parent.parent / "ibm_quantum_results"


def get_service() -> QiskitRuntimeService:
    return QiskitRuntimeService(channel="ibm_quantum_platform", token=get_ibm_token())


def pick_backend(service: QiskitRuntimeService, preferred: list[str]):
    backends = {b.name: b for b in service.backends()}
    candidates = [backends[n] for n in preferred if n in backends]
    if not candidates:
        candidates = service.backends(operational=True)
    return min(candidates, key=lambda b: b.status().pending_jobs)


def plan_job(
    seed: int = 42,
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
    plan = TrajectoryPlan(
        graph=graph, source_node=0, seed=seed, init_layers=init_layers, n_steps=n_steps
    )

    labels, circuits = [], []
    for step in range(n_steps + 1):
        for quenched in (False, True):
            qc = build_circuit(plan, step, quenched, measure=True)
            labels.append((step, quenched))
            circuits.append(pm.run(qc))

    depths = [c.depth() for c in circuits]
    two_q = [sum(n for name, n in c.count_ops().items() if name in ("cx", "cz", "ecr", "rzz")) for c in circuits]
    total_shots = shots * len(circuits)

    report = {
        "backend": backend.name,
        "pending_jobs": backend.status().pending_jobs,
        "n_circuits": len(circuits),
        "shots_per_circuit": shots,
        "total_shots": total_shots,
        "depth_min": min(depths),
        "depth_max": max(depths),
        "depth_mean": round(float(np.mean(depths)), 1),
        "two_q_gates_mean": round(float(np.mean(two_q)), 1),
    }
    return service, backend, plan, labels, circuits, shots, report


def print_report(report: dict) -> None:
    print("=== Real-hardware job plan (NOT submitted yet) ===")
    for k, v in report.items():
        print(f"  {k}: {v}")
    print(
        "  budget note: free plan = 10 QPU-minutes/month; a job this size "
        "(small qubit count, shallow depth) typically consumes on the order "
        "of tens of seconds, but this is an estimate, not a guarantee."
    )


def submit(confirm: bool, **plan_kwargs):
    if not confirm:
        raise RuntimeError("submit() called without confirm=True -- refusing to spend QPU quota")

    service, backend, plan, labels, circuits, shots, report = plan_job(**plan_kwargs)
    print_report(report)

    sampler = SamplerV2(mode=backend)
    job = sampler.run(circuits, shots=shots)
    print(f"Submitted job_id={job.job_id()} to {backend.name}. Waiting for result...")
    result = job.result()

    ideal = {(r["step"], r["quenched"]): r for r in ideal_trajectory(plan)}
    graph = plan.graph
    n = graph.number_of_nodes()

    RESULTS_DIR.mkdir(exist_ok=True)
    out_path = RESULTS_DIR / f"ibm_real_{backend.name}_{job.job_id()}.csv"
    rows = []
    for (step, quenched), pub_result in zip(labels, result):
        counts = pub_result.data.c.get_counts()
        ideal_z = ideal[(step, quenched)]["z"]
        for node in graph.nodes():
            z_real = node_z_from_counts(counts, n, node)
            rows.append(
                {
                    "step": step,
                    "quenched": quenched,
                    "node": node,
                    "z_ideal": ideal_z[node],
                    "z_real_hardware": z_real,
                    "abs_error": abs(z_real - ideal_z[node]),
                }
            )

    with open(out_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    errs = [r["abs_error"] for r in rows]
    print(f"Saved {out_path}")
    print(f"mean |Z_real - Z_ideal| = {np.mean(errs):.4f}, max = {np.max(errs):.4f}")
    return out_path, rows
