# entcurv — Entanglement-Induced Curvature in Tensor Network Toy Models

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](docs/INSTALL.md)
[![Tests: 21 passing](https://img.shields.io/badge/tests-21%20passing-brightgreen.svg)](docs/TESTING.md)

A small, exactly-computable toy model exploring whether a notion of
**effective curvature** can be defined from the entanglement structure of
a quantum state living on a graph, and whether local perturbations to that
entanglement propagate through the graph the way a signal inside a
lightcone would — now with a pilot validation of that propagation signal
on real IBM Quantum hardware.

This is **not** a derivation of general relativity, and it does not claim
to prove that spacetime curvature emerges from entanglement. It defines
one concrete, falsifiable observable, computes it exactly on small
systems, reports what happens, and — as far as a free cloud-quantum-computing
budget allows — checks whether the same signal survives on real hardware.
That is the entire scope.

**Free and open source (MIT license) — clone it, run it, change it, cite
it.** The full paper is in
[`paper_latex_source/paper/paper.pdf`](paper_latex_source/paper/paper.pdf).

## Quick start

```bash
git clone https://github.com/elianalfonsolopezpreciado/entcurv.git
cd entcurv
python3 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt

pytest tests/ -v                                       # 21 passed, < 1s

python scripts/run_experiment.py --topology ring --size 16 --seed 0 --n-steps 10
```

That last command writes `results/propagation_ring.csv` and
`results/propagation_ring.png` — the core observable ($K_v$) computed
exactly, end to end, in a few seconds. See
[docs/INSTALL.md](docs/INSTALL.md) for platform-specific details and
[docs/RUNNING_EXPERIMENTS.md](docs/RUNNING_EXPERIMENTS.md) for the full
CLI reference (other topologies, tuning `--n-steps`/`--curvature-radius`,
output format).

## Documentation

This README is the overview. For depth, see `docs/`:

| Document | What's in it |
|---|---|
| [docs/INSTALL.md](docs/INSTALL.md) | Platform-by-platform setup, troubleshooting |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Module map, full data flow of one experiment, where the size limits come from, extension points |
| [docs/PHYSICS_MODEL.md](docs/PHYSICS_MODEL.md) | The math, line-by-line: the state construction, entropy, $K_v$, the quench invariant, causal (matching-based) evolution |
| [docs/API_REFERENCE.md](docs/API_REFERENCE.md) | Every public function/class in `entcurv/` and `ibm_validation/`, signatures and semantics |
| [docs/RUNNING_EXPERIMENTS.md](docs/RUNNING_EXPERIMENTS.md) | Full CLI flag reference, output format, sizing guidance |
| [docs/IBM_QUANTUM_VALIDATION.md](docs/IBM_QUANTUM_VALIDATION.md) | The real-hardware pipeline in full detail: what it measures and why, the qubit-ordering bug we found and fixed, budget management |
| [docs/TESTING.md](docs/TESTING.md) | What every one of the 21 tests checks, and why each one exists |
| [docs/REPRODUCING_THE_PAPER.md](docs/REPRODUCING_THE_PAPER.md) | Every figure/table in the paper mapped to the command that produced it — including an honest list of which ones currently lack a committed reproduction script |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Prioritized list of what would most improve this project, from a one-file addition to explicitly-out-of-scope ideas |

## The conjecture, precisely

Place one qubit on every node of a graph `G`. For a node `v` and radius
`r`, let `B_v(r)` be the set of nodes within graph distance `r` of `v`,
and `S(B_v(r))` the von Neumann entanglement entropy of that region for
some global pure state `|psi>`. Define the **entropic curvature** at `v`:

```
K_v(r) = S(B_v(r+1)) - 2 S(B_v(r)) + S(B_v(r-1))
```

the discrete radial second difference of entanglement entropy — the
graph-and-entropy analogue of a Laplacian probing how "extra" or
"deficient" entanglement accumulates around `v` compared to its
neighborhood. `K_v > 0` / `< 0` / `= 0` are read as regions of effective
positive / negative / flat entropic curvature. This is a definition, not
a physical claim.

The dynamical question: if you locally perturb the entanglement near a
node and let the system evolve under local (nearest-neighbor-on-the-graph)
unitary gates, does the resulting change in `K_v` spread through the graph
with a finite, roughly constant velocity — the entanglement-theoretic
analogue of a Lieb-Robinson bound / effective lightcone? See
[docs/PHYSICS_MODEL.md](docs/PHYSICS_MODEL.md) for the full derivation
chain from this definition down to the code.

## What's implemented (and what isn't)

| Phase from the original proposal | Status |
|---|---|
| Graph + tensor-network state construction | done |
| Entanglement entropy / mutual information | done |
| `K_v` curvature observable | done |
| Local quench + causal (matching-based) evolution | done |
| Propagation / lightcone measurement, control vs. quenched | done |
| Statistics over many seeds/topologies | supported via CLI, not run at scale in this repo's committed scripts |
| Pilot validation on real quantum hardware | done, at small scale — see below |
| Fitting a discrete wave/diffusion equation for `K_v` | **not implemented** — left as a follow-up once more propagation data exists |
| Variable bond-dimension MPS/PEPS/MERA/HaPPY contraction | **not implemented** — see [docs/ROADMAP.md](docs/ROADMAP.md) |

### Why exact statevectors instead of bond-dimension-limited tensor networks

The original proposal describes varying a bond dimension `chi` and using
proper MPS/PEPS/MERA contractions (e.g. `quimb`/`tensornetwork`). That is
the more scalable long-term approach, but it's also a significantly larger
engineering effort (canonical forms, truncation, contraction ordering)
and, unlike exact diagonalization, introduces approximation error that
has to be separately validated.

The classical results in this repo were computed on **CPU-only** hardware
— 4 vCPUs, ~15 GB RAM, no GPU. Given that ceiling, this project instead
represents the network state as an exact dense statevector (one qubit per
node, entanglement induced by applying local unitary gates along the
graph's edges) and computes reduced density matrices by exact partial
trace. This is equivalent to an (implicitly) unbounded-bond-dimension
tensor network — exact, simple to test, and correct by construction — at
the cost of scaling as `2^N`. See `entcurv/linalg.py` for the resulting
hard caps (and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for why each
number is what it is):

- `MAX_NETWORK_QUBITS = 18` (statevector size, cheap: `2^18` complex128 ≈ 4 MB)
- `MAX_SUBSYSTEM_QUBITS = 13` (reduced-density-matrix diagonalization is
  the real cost; `2^13 x 2^13` complex128 ≈ 1.1 GB, safe on 15 GB RAM.
  Each `+1` roughly doubles memory and runtime.)

`curvature_map` silently skips any node whose radius-`(r+1)` ball exceeds
the cap rather than crashing. Swapping in a real bond-dimension-limited
contraction backend (`quimb`) to reach larger `N`, or a GPU-accelerated
exact backend to raise these caps directly, are both natural next steps
— see [docs/ROADMAP.md](docs/ROADMAP.md).

### A subtlety the tests pin down

A unitary applied entirely within a region cannot change that region's
reduced-density-matrix eigenvalues (unitary conjugation preserves
spectrum). So a single local single-qubit "quench" gate has **zero**
immediate effect on any entanglement entropy or `K_v` — the perturbation
only becomes visible once subsequent *entangling* gates spread it into
the neighborhood. `propagation_experiment` is built around this: it runs
a control trajectory and a quenched trajectory from the same initial
state, driven by the *identical* sequence of random evolution gates, and
reports `|K_v^quenched(t) - K_v^control(t)|`. `tests/test_curvature.py`
and `tests/test_dynamics.py` assert this invariance directly.

A second subtlety fixed during development: a "layer" of gates must be
applied on a **matching** (vertex-disjoint edges) for "one step" to mean
"at most one graph hop of causal influence." Looping over all of a
graph's edges in arbitrary order lets a signal cross several edges within
one nominal layer whenever consecutive edges share a qubit, which
silently destroys any attempt to read off a propagation speed. See
`entcurv.dynamics.edge_matchings`.

Full write-up of both, with the reasoning behind each fix, in
[docs/PHYSICS_MODEL.md](docs/PHYSICS_MODEL.md).

## Project layout

```
entcurv/
  graphs.py      graph generators (ring, square/hex lattice, tree, Erdos-Renyi, random regular)
  states.py      NetworkState: one qubit per node, gate application
  linalg.py      statevector gate application, Haar-random unitaries, partial trace
  entropy.py     von Neumann entropy, mutual information
  curvature.py   ball entropy profiles, K_v, curvature_map
  dynamics.py    local quench, causal brickwork evolution, propagation_experiment
scripts/
  run_experiment.py   CLI: build a graph, run the propagation experiment, save CSV + plots
tests/                pytest suite, 21 tests (entropy sanity checks, unitary invariance, reproducibility)
results/              CSV data + PNG plots from example runs
ibm_validation/        optional: translate + verify + run the same experiment on real IBM Quantum hardware
ibm_quantum_results/   raw CSV + PNG from real-hardware runs
paper_latex_source/    the paper itself (LaTeX source + compiled PDF)
docs/                  detailed technical documentation (see table above)
```

## Running it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

pytest tests/ -v

python scripts/run_experiment.py --topology ring --size 16 --seed 0 --n-steps 10
python scripts/run_experiment.py --topology square --rows 4 --cols 4 --seed 1
python scripts/run_experiment.py --topology tree --depth 3 --seed 2
python scripts/run_experiment.py --topology er --size 12 --p 0.3 --seed 3
```

Each run writes `results/propagation_<tag>.csv` (raw `{step, node,
distance, delta_K}` records) and `results/propagation_<tag>.png` (mean
`|delta_K|` vs. distance per timestep, and an "effective propagation
front" vs. step). Full flag reference:
[docs/RUNNING_EXPERIMENTS.md](docs/RUNNING_EXPERIMENTS.md).

## Example result

On a 16-node ring (`results/propagation_ring_large.png`), the maximum
distance at which the quenched trajectory measurably diverges from the
control grows from ~3 hops at step 1 to ~6 hops by step 7-9 — a finite,
roughly monotonic propagation front, consistent with (though not proof
of) a Lieb-Robinson-style bounded velocity for the spread of the
entropic-curvature perturbation.

## Hybrid validation on real IBM Quantum hardware

`ibm_validation/` translates the exact same control/quenched trajectory
that `entcurv.dynamics.propagation_experiment` runs into Qiskit circuits
and executes them on real IBM Quantum hardware, to see how physical noise
degrades the propagation-front signal relative to the exact (noiseless)
simulation. Full technical write-up:
[docs/IBM_QUANTUM_VALIDATION.md](docs/IBM_QUANTUM_VALIDATION.md).

**Observable substitution, stated plainly:** the free IBM Quantum plan
grants 10 QPU-minutes/month. Reconstructing `K_v` on hardware would
require full state tomography of each ball `B_v(r)` — exponentially many
measurement settings — which is not affordable at that budget even for
tiny subsystems. `ibm_validation` instead measures the much cheaper
per-node `⟨Z_v⟩` (a single measurement setting, exact and shot-noise-only
in the noiseless case) as a proxy for "how far did the local quench's
measurable effect spread by step t, and how does that compare between an
identically-seeded control and quenched trajectory." It is *not* a
hardware measurement of entropic curvature — see `ibm_validation/reference.py`,
which still computes the exact `K_v` classically (for free) alongside
`⟨Z_v⟩` so the two can be read side by side.

Pipeline, in order (each step gates the next — nothing touches real
hardware until the first two pass):

1. `python -m ibm_validation.local_check` — proves the Qiskit translation
   is bit-exact against entcurv's own statevector (fidelity 1.0 to
   floating-point precision) and that count-parsing recovers `⟨Z_v⟩`
   within shot noise. Free, local, ~seconds.
2. `python -m ibm_validation.noisy_rehearsal` — reruns the same circuits
   through a fake backend built from real calibration data
   (`fake_fez`/`fake_marrakesh`), previewing realistic noise degradation
   and the transpiled depth/gate count you'd actually pay for. Free, local.
3. `ibm_validation/submit_real.py` — `plan_job()` builds + transpiles the
   job and prints a cost estimate without touching the network; `submit()`
   requires `confirm=True` and prints a full plan before spending any
   quota. One token, stored in a local, gitignored `.env`
   (`IBM_QUANTUM_TOKEN=...`), never committed or logged.

### Example run (2026-08-08)

5-node ring, `source_node=0`, `seed=42`, `init_layers=1`, `n_steps=3`, one
batched `SamplerV2` job of 8 circuits (control + quenched, steps 0-3) at
2048 shots each, submitted to `ibm_marrakesh` (job `d9roetfpemts73cssj00`).

- **QPU time charged: 7 seconds** (of the 600s/month free-plan budget).
- Transpiled depth 76-142 gates, ~28-29 two-qubit gates per circuit.
- Mean `|⟨Z_v⟩_hardware - ⟨Z_v⟩_ideal|` grew with circuit depth as
  expected: **0.034 (step 0) → 0.024 → 0.054 → 0.083 (step 3)**.
- Despite that per-value noise, the propagation *signal* survives: the
  hardware-measured `Δ⟨Z_v⟩(t)` correlates with the ideal prediction at
  **Pearson r = 0.945** across all (node, step) pairs. Raw data:
  [`ibm_quantum_results/ibm_real_ibm_marrakesh_d9roetfpemts73cssj00.csv`](ibm_quantum_results/ibm_real_ibm_marrakesh_d9roetfpemts73cssj00.csv);
  plot: [`ibm_quantum_results/ibm_real_vs_ideal.png`](ibm_quantum_results/ibm_real_vs_ideal.png).

This is a single seed, single topology, single small backend — a
proof-of-concept that the hybrid pipeline works end to end within a
free-tier budget, not a systematic noise study. See
[docs/IBM_QUANTUM_VALIDATION.md](docs/IBM_QUANTUM_VALIDATION.md) §6 for
what a systematic version of this would need.

## Honest limitations

- System sizes are small (up to ~13-18 qubits) because the classical
  results run on CPU-only, ~15 GB RAM hardware with exact diagonalization.
  This is a toy model in the literal sense.
- `K_v` is a *definition*, motivated by analogy to a discrete Laplacian
  of entropy; nothing here establishes it equals, or is proportional to,
  any curvature of physical spacetime.
- No wave/diffusion equation for `K_v` has been fit or tested — the repo
  produces the raw propagation data needed to attempt that, but the
  ansatz-fitting step (Phase 5 of the original proposal) is future work.
- Results here are from single seeds per topology for illustration, not
  a statistical study across many random graphs/seeds — the CLI supports
  that, but it hasn't been run at scale in this repo's committed scripts.
- The real-hardware pilot measures a single-qubit proxy (`⟨Z_v⟩`), not
  `K_v` itself, is a single seed/topology, and has no error mitigation
  applied — see [docs/IBM_QUANTUM_VALIDATION.md](docs/IBM_QUANTUM_VALIDATION.md).
- Four of the paper's figures/tables (curvature maps, size-dependence
  sweep, bond-dimension truncation, multi-seed statistics) don't currently
  have a committed reproduction script in this repo — see
  [docs/REPRODUCING_THE_PAPER.md](docs/REPRODUCING_THE_PAPER.md) for
  exactly which, and [docs/ROADMAP.md](docs/ROADMAP.md) for what's needed.

## Citation

```bibtex
@software{lopez_preciado_entcurv_2026,
  author  = {López Preciado, Elian Alfonso},
  title   = {entcurv: Entanglement-Induced Curvature in Tensor Network Toy Models},
  year    = {2026},
  url     = {https://github.com/elianalfonsolopezpreciado/entcurv}
}
```

See [CITATION.cff](CITATION.cff) (GitHub renders a "Cite this repository"
button from it automatically).

## License

[MIT](LICENSE) — free to use, modify, and redistribute, for any purpose,
with attribution. See [LICENSE](LICENSE) for the full text.
