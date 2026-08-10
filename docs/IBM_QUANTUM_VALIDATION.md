# Real-hardware validation pipeline (`ibm_validation/`)

This is the companion package behind Section 6 of the paper ("Hybrid
validation on real quantum hardware"). It translates the exact same
control/quenched trajectory `entcurv.dynamics.propagation_experiment`
runs classically into Qiskit circuits, and executes them on real IBM
Quantum hardware. This document covers everything needed to rerun it,
extend it, or understand exactly what it does and does not measure.

**This package is optional.** Nothing under `entcurv/`, `scripts/`, or
`tests/` imports it or depends on it. If you only care about the
classical toy model, skip this document.

## 0. What it does *not* measure, and why

The observable this pipeline validates on hardware is **not** `K_v`. `K_v`
is built from von Neumann entropy of reduced density matrices, which
require full quantum state tomography to recover from a real device — a
`k`-qubit subsystem needs `4**k - 1` independent measurement settings
(all non-identity Pauli strings). Even the smallest nontrivial ball on a
ring (`k=3`: a node and its two neighbors) needs 63 settings, and a full
curvature map needs this for balls of radius 0/1/2 at every node, for
both trajectories, at every step. IBM Quantum's free "Open" plan grants
**10 QPU-minutes per calendar month**, total. Full tomography at this
scale is off by roughly two to three orders of magnitude from that
budget.

Instead, the pipeline measures the single-qubit expectation value
`Z_v(t) = <psi(t)|Z_v|psi(t)>` — obtainable from **one** measurement
setting (computational-basis sampling) — and defines
`delta_Z_v(t) = |Z_v^quenched(t) - Z_v^control(t)|` in direct structural
analogy to `delta_K_v(t)`. It is a legitimate, if narrower, probe of the
same underlying question (does a local perturbation's measurable effect
spread outward with a bounded front, and how does hardware noise degrade
it?), built from the identical paired-trajectory construction as the main
experiment. See `ibm_validation/reference.py`, which computes exact `K_v`
*and* exact `Z_v` classically (at zero cost) so the two can be read side
by side — only `Z_v` is ever measured on real hardware.

## 1. Setup

Requires a free IBM Quantum account (quantum.ibm.com) and an API token
(Account → API Token).

```bash
pip install qiskit qiskit-aer qiskit-ibm-runtime   # already in requirements.txt
echo "IBM_QUANTUM_TOKEN=<your token>" > .env
```

`.env` is gitignored — `ibm_validation/config.py` loads it with a small
hand-rolled parser (no `python-dotenv` dependency) and never logs or
prints the token. **Never commit `.env`, and never paste your token into
a script or an issue.**

## 2. The pipeline, stage by stage

Each stage gates the next. Do not skip stages 1–2 before touching real
hardware — they are free, take seconds, and are the only thing standing
between a bug in the translation and wasted QPU quota.

### Stage 1 — `python -m ibm_validation.local_check`

Free, local, no network access beyond nothing. Two checks:

1. **Exact statevector check**: builds every `(step, trajectory)`
   circuit via `ibm_validation.translate.build_circuit(..., measure=False)`,
   runs it through Qiskit's noiseless `Statevector.from_instruction`, and
   compares single-qubit marginal probabilities against
   `ibm_validation.reference.ideal_trajectory`'s exact `Z_v` (computed
   independently, through `entcurv.states.NetworkState` directly). This
   must pass with error `< 1e-9` — anything larger means the gate
   translation is wrong, and the script asserts on it rather than
   printing a warning.
2. **Shot-noise sampling check**: reruns the same circuits with
   measurement, through `qiskit_aer.AerSimulator` (still noiseless), and
   confirms `Z_v` estimated from measurement counts
   (`node_z_from_counts`) converges to the exact value within the
   expected binomial shot-noise scale. This validates the
   counts-bitstring-to-node-index parsing that the real-hardware stage
   also depends on.

### Stage 2 — `python -m ibm_validation.noisy_rehearsal`

Free, local. Reruns the same circuits, transpiled
(`generate_preset_pass_manager(optimization_level=3, ...)`) for a
**fake backend built from real calibration snapshots**
(`qiskit_ibm_runtime.fake_provider.FakeFez` /
`FakeMarrakesh`, matching the actual real-hardware candidates), simulated
via `AerSimulator.from_backend(fake_backend)`. Reports transpiled circuit
depth, two-qubit gate count, and the resulting `Z_v` deviation from ideal
— an honest advance estimate of what real hardware will look like,
without spending any quota.

### Stage 3 — `ibm_validation/submit_real.py` (spends real quota)

Two-phase by design:

- **`plan_job(**kwargs) -> (service, backend, plan, labels, circuits, shots, report)`**
  connects to `QiskitRuntimeService`, picks the least-busy backend from a
  preferred list, transpiles every circuit, and returns a `report` dict
  (backend name, pending-job count, circuit count, shots, depth
  min/max/mean, mean two-qubit gate count) — **without ever calling
  `sampler.run(...)`**. Nothing in `plan_job` submits a job or spends QPU
  time.
- **`print_report(report)`** prints that plan for human review.
- **`submit(confirm: bool, **plan_kwargs)`** raises `RuntimeError` unless
  called with `confirm=True` — this is a deliberate, explicit guard
  against accidentally spending quota. Only when `confirm=True` does it
  build a `SamplerV2`, call `.run(circuits, shots=shots)` (batched — all
  circuits in one job, to minimize per-job overhead against the
  time budget), wait for the result, compute `Z_v` from the returned
  counts, save a CSV to `ibm_quantum_results/`, and print a summary.

```python
from ibm_validation.submit_real import plan_job, print_report, submit

# inspect the plan first, at zero cost:
service, backend, plan, labels, circuits, shots, report = plan_job()
print_report(report)

# only once you're happy with the plan:
submit(confirm=True)
```

### Stage 4 — `python -m ibm_validation.make_paper_figure <csv_path>`

Rebuilds `paper_latex_source/paper/figures/ibm_hardware_validation.png`
from a completed run's saved CSV: mean `|delta_Z_v(t)|` (ideal vs. real)
by step, and a per-`(node, step)` scatter of hardware-measured vs. ideal
`delta_Z_v(t)` with the Pearson correlation annotated.

## 3. The qubit-ordering subtlety (read this before extending the translator)

`entcurv.linalg.apply_gate` treats the first target index as the
tensor-product-major axis: for a 2-qubit gate applied to entcurv nodes
`(a, b)`, the matrix `u` is expressed in the basis `|a>|b>` with `a`
more significant. Qiskit's `qargs` convention is little-endian (the last
qarg is the most-significant qubit of the returned statevector's integer
indexing). These conventions disagree, and getting the translation wrong
does *not* raise an error — it silently produces a different, wrong
circuit that still runs and returns plausible-looking (but incorrect)
numbers.

This was resolved empirically, not by assumption: a short script
constructed the same 2-gate sequence through both `entcurv.linalg.apply_gate`
and Qiskit's `UnitaryGate`, and compared the resulting statevectors under
every combination of `[a,b]` vs. `[b,a]` qarg order and
identity vs. bit-reversed final-state indexing. The one combination that
gives fidelity `1.0` to floating-point precision: **append every entcurv
edge gate on `(a, b)` to Qiskit qargs `[b, a]` (reversed)**; no
relabeling is needed at read-out time because Qiskit's own
`Statevector.probabilities([qubit])` and count-based bitstring parsing
(`bitstring[n - 1 - node]`, since we measure qubit `v` into classical bit
`v`) already handle the little-endian convention consistently once the
gate order is fixed. This is implemented once, centrally, in
`ibm_validation.translate._append_edge_gate` — any new circuit-building
code should go through `translate.build_circuit` /
`translate.TrajectoryPlan` rather than reimplementing gate application,
to avoid reintroducing this bug.

If you ever change `entcurv.linalg.apply_gate`'s convention, or add a new
translation target (a different SDK, a different hardware provider),
**do not trust reasoning about bit order — verify empirically** the same
way: build a short circuit both ways, compare statevectors directly, and
assert fidelity `1.0` before trusting anything built on top of it. Stage
1 of the pipeline (`local_check.py`) is exactly this verification,
generalized to the full trajectory and wired in as a hard `assert`.

## 4. Budget management

The Open plan's 10 QPU-minutes/month is charged per job, based on actual
device execution time (`job.metrics()["usage"]["qpu_charge_time_seconds"]`),
not wall-clock time including queueing. Concretely, from the run reported
in the paper: 8 circuits (5-qubit ring, control+quenched × 4 steps),
2048 shots each, batched into **one** `SamplerV2` job, cost **7 seconds**
of QPU time. Practical guidance for staying well within budget:

- **Batch circuits into one job.** Submitting `SamplerV2.run(circuits, ...)`
  with a list is far cheaper than one job per circuit — per-job overhead
  is real and adds up.
- **Rehearse against a fake backend first** (Stage 2) to get a depth and
  two-qubit-gate-count estimate before committing real quota; deeper
  circuits (more evolution steps, larger graphs, more entangling layers)
  cost more QPU time and — separately — accumulate more noise.
  `noisy_rehearsal.py`'s reported depth/gate-count numbers were, in
  practice, close to what was later observed on the real device for the
  same circuits.
- **Keep shots modest.** 2048 shots/circuit was enough to resolve the
  `Z_v` signal against the shot-noise floor for this pilot; there's no
  need to default to very high shot counts unless you specifically need
  tighter statistics.
- **Check `job.metrics()` after every submission** to track actual spend
  against the monthly allowance — see the snippet in
  `ibm_validation/submit_real.py`'s docstring-adjacent usage, or:

```python
from ibm_validation.submit_real import get_service
service = get_service()
job = service.job("<job_id>")
print(job.metrics()["usage"])  # {'qpu_charge_time_seconds': ..., 'status': 'complete'}
```

## 5. Reproducibility caveat

Unlike everything under `entcurv/`, a real-hardware run is **not**
bit-reproducible from a seed. `ibm_validation.reference.ideal_trajectory`
(the classical side) is exactly reproducible; the real-device
measurement is not, because the device's calibration (gate fidelities,
readout error, T1/T2 times) drifts from job to job. The specific numbers
reported in the paper for the single-seed pilot (mean absolute error
0.050, Pearson `r=0.945`) are tied to job `d9roetfpemts73cssj00` on
`ibm_marrakesh`, submitted 2026-08-08; the 20-seed replication numbers
(Section 6 below) are tied to job `d9stjkopdb6s73e6f9d0` on
`ibm_marrakesh`, submitted 2026-08-10. A rerun with the identical seeds
and circuits will land on a different (though, if the pipeline and
device are both healthy, qualitatively similar) result.

## 6. Multi-seed replication (pre-registered)

The single-seed result above (seed 42) cannot by itself distinguish "this
protocol reliably tracks the ideal signal" from "this seed happened to
land well" — the same concern that motivated Pilot 2's multi-seed
replication (see `RENYI2_PROTOCOL.md`). We applied the identical
pre-registration discipline here, via `ibm_validation/submit_z_multiseed.py`:

- **Acceptance rule, fixed before touching hardware**: seed range 0–19,
  `ring(5)`, same construction as the single-seed pilot; accept a seed if
  `max_{node,step} |ideal delta Z_v| > 0.15` (well above the
  ~0.01–0.05 noise floor the single-seed pilot's rehearsal established).
  A free classical scan found `delta_Z_v`'s ideal signal both stronger
  and far more consistently present than Renyi-2's (median peak signal
  0.52 vs. 0.05), so the first 20 seeds tried (0–19) all pass — no
  filtering of a larger range was needed. `verify_preregistration()`
  recomputes `PREREGISTERED_SEEDS` from the rule itself, the same pattern
  as the Renyi-2 replication.
- All 160 circuits (20 seeds × 8 circuits each) were batched into one
  job, submitted to `ibm_marrakesh` (job `d9stjkopdb6s73e6f9d0`,
  2026-08-10), and completed in **90 seconds of QPU time**.

**Unlike Pilot 2, this replication is unambiguously good news for the
original single-seed number:**

| Statistic | Single seed (42) | 20-seed replication |
|---|---|---|
| Correlation, pooled (`n=400`, seed×node×step) | — | `r=0.980`, `p≈2e-280` |
| Correlation, per seed (`n=20` each, mirrors the single-seed statistic) | `r=0.945` | mean `r=0.969`, **std. 0.024**, range 0.888–0.997 |
| Correlation restricted to large-signal points only (`|delta_ideal|>0.15`, `n=131`) | — | `r=0.991` — *higher*, not lower, than the pooled value |
| Compression factor (regression slope, real vs. ideal) | — | mean 0.857, std. 0.066 |

Regenerate the figure and all numbers above with:

```bash
python -m ibm_validation.make_z_multiseed_figure ibm_quantum_results/ibm_z_multiseed_ibm_marrakesh_d9stjkopdb6s73e6f9d0.csv
```

Two things worth noting about why this one replicated so much more
cleanly than Pilot 2's:

1. **No trivial-near-zero-point inflation.** Unlike Pilot 2, where the
   pooled `r=0.67` was substantially propped up by `t=0,1` points sitting
   near the origin by construction (the zero-immediate-effect invariant),
   restricting Pilot 1's replication to only the largest-signal points
   *increases* `r` (0.980 → 0.991) rather than decreasing it — the
   correlation is not an artifact of easy agreement near zero.
2. **Circuit cost.** `delta_Z_v(t)` is measured from an 8-circuit job at
   5 qubits/circuit (one measurement setting, single-qubit expectation
   value); Pilot 2's Renyi-2 protocol needs `2N=10` qubits/circuit (two
   full copies) and a higher-order, cross-copy parity statistic. More
   qubits and more circuit depth give real device noise more opportunity
   to act, and a more fragile, higher-order observable amplifies whatever
   noise does act — a plausible mechanistic reason Pilot 1 tolerates
   hardware noise more gracefully than Pilot 2, consistent across every
   seed tested rather than just the one each pilot originally reported.

## 7. Extending this pilot

Natural next steps, none of which are attempted in this repo (see the
paper's Discussion, "What would be needed to connect to real gravity",
item (v)):

- **Larger QPU-time budget** (a paid plan) would allow either a
  systematic study across more seeds/topologies at the same `delta_Z_v`
  proxy, or a genuine (if still small) hardware measurement of `K_v`
  itself for a single small ball.
- **Shot-efficient tomography** (e.g. classical shadows — Huang, Kueng,
  Preskill 2020, cited in the paper) could reconstruct multiple
  observables, including entropy-adjacent quantities, from a shared pool
  of randomized measurements rather than one measurement setting per
  observable, substantially reducing the cost of approaching an actual
  `K_v` measurement on hardware.
- **Error mitigation** (zero-noise extrapolation, readout-error
  correction — not applied in the reported pilot) would separate genuine
  device noise from what a mitigated result would look like, at the cost
  of additional circuit executions (and therefore QPU time) per data
  point.
