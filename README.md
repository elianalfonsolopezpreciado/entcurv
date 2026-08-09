# entcurv — An Entropic Curvature Observable on Graph-Supported Quantum States

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](docs/INSTALL.md)
[![Tests: 28 passing](https://img.shields.io/badge/tests-28%20passing-brightgreen.svg)](docs/TESTING.md)
[![v2.0.0](https://img.shields.io/badge/version-v2.0.0-blueviolet.svg)](https://github.com/elianalfonsolopezpreciado/entcurv/releases/tag/v2.0.0)

A small, exactly-computable toy model exploring whether a notion of
**effective curvature** can be defined from the entanglement structure of
a quantum state living on a graph, and whether local perturbations to that
entanglement propagate through the graph the way a signal inside a
lightcone would — calibrated analytically against known entanglement
structure, and validated with two pilots on real IBM Quantum hardware.

This is **not** a derivation of general relativity, and it does not claim
to prove that spacetime curvature emerges from entanglement. It defines
one concrete, falsifiable observable, computes it exactly on small
systems, checks it against independently-derived closed-form answers,
reports what happens, and — as far as a free cloud-quantum-computing
budget allows — checks whether the same signal survives on real hardware.
That is the entire scope.

**Free and open source (MIT license) — clone it, run it, change it, cite
it.** The full paper is in
[`paper_latex_source/paper/paper.pdf`](paper_latex_source/paper/paper.pdf).

## What's new in v2

The [v1.0.0](https://github.com/elianalfonsolopezpreciado/entcurv/releases/tag/v1.0.0)
release was reviewed and found wanting on several specific points; v2
addresses each directly rather than superficially:

| v1 gap | v2 fix |
|---|---|
| Title implied a real tensor-network implementation | Retitled to describe what's actually built: an entropic curvature observable on graph-supported quantum states |
| $K_v$ never checked against known entanglement structure | New [analytical calibration](docs/ANALYTICAL_RESULTS.md): 4 canonical states (product, Bell pair, GHZ, W), closed-form $K_v$ derived and matched to floating-point precision |
| Propagation front read off one arbitrary 5% threshold | Front now **fit** with an error bar, checked across 4 thresholds, compared to the circuit's *exact* causal bound |
| 20 seeds, no hypothesis testing | 100 seeds/topology + a 300-run size-scaling sweep, with a Kolmogorov–Smirnov test and a slope-vs-$N$ regression ($p$-value, $R^2$) |
| Hardware pilot measured a non-entropy proxy ($\langle Z_v\rangle$) | New second pilot measures an actual **Renyi-2 entropy** via a two-copy destructive-SWAP-test protocol, verified exactly before touching hardware |
| Thin literature review | 10 new, individually verified citations, woven into the introduction's discussion, not just appended to the bibliography |
| Discrete, low-color curvature-map figures | Regenerated with continuous colorbars (in bits) |
| 2 of 6 paper figures had no committed reproduction script | Down to 1 (bond-dimension truncation) — see [docs/REPRODUCING_THE_PAPER.md](docs/REPRODUCING_THE_PAPER.md) |

Full diff in the [v2.0.0 release notes](https://github.com/elianalfonsolopezpreciado/entcurv/releases/tag/v2.0.0).
v1.0.0 remains tagged for reference.

## Quick start

```bash
git clone https://github.com/elianalfonsolopezpreciado/entcurv.git
cd entcurv
python3 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt

pytest tests/ -v                                       # 28 passed, ~15s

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
| [docs/ANALYTICAL_RESULTS.md](docs/ANALYTICAL_RESULTS.md) | **New in v2.** Closed-form $K_v$ derivations for product/Bell/GHZ/W states, with proofs |
| [docs/API_REFERENCE.md](docs/API_REFERENCE.md) | Every public function/class in `entcurv/` and `ibm_validation/`, signatures and semantics |
| [docs/RUNNING_EXPERIMENTS.md](docs/RUNNING_EXPERIMENTS.md) | Full CLI flag reference, output format, sizing guidance |
| [docs/IBM_QUANTUM_VALIDATION.md](docs/IBM_QUANTUM_VALIDATION.md) | The `⟨Z_v⟩`-proxy hardware pilot in full detail: what it measures and why, the qubit-ordering bug we found and fixed, budget management |
| [docs/RENYI2_PROTOCOL.md](docs/RENYI2_PROTOCOL.md) | **New in v2.** The two-copy Renyi-2 hardware pilot: the destructive-SWAP-test protocol, its derivation, and its pre-hardware verification |
| [docs/TESTING.md](docs/TESTING.md) | What every one of the 28 tests checks, and why each one exists |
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
a physical claim — and, as of v2, one checked against independently
derived closed-form answers on four canonical states (see below) rather
than only against its own empirical behavior.

The dynamical question: if you locally perturb the entanglement near a
node and let the system evolve under local (nearest-neighbor-on-the-graph)
unitary gates, does the resulting change in `K_v` spread through the graph
with a finite, roughly constant velocity — the entanglement-theoretic
analogue of a Lieb-Robinson bound / effective lightcone? See
[docs/PHYSICS_MODEL.md](docs/PHYSICS_MODEL.md) for the full derivation
chain from this definition down to the code.

## Analytical calibration (new in v2)

Before trusting `K_v`'s empirical behavior on random circuits, we derive
its exact value on four states with independently known entanglement
structure and check the simulation matches to floating-point precision:

- **Product state**: `K_v = 0` everywhere (trivial).
- **Bell pair**: `K_v` is supported *only* near the graph-distance shells
  where a ball's membership with respect to the pair changes — a static,
  dynamics-independent proof of locality.
- **GHZ state**: an exact four-case classification —
  `K_v ∈ {0, -1, +1, 0}` depending on where a node's ball sequence
  crosses from "proper subset" to "the whole graph."
- **W state**: `S(A) = H(|A|/N)` (binary Shannon entropy) for any subset,
  giving a smooth, non-trivial closed form for `K_v(r)` computable purely
  from graph-distance ball sizes.

```bash
pytest tests/test_analytical.py -v
```

Full derivations: [docs/ANALYTICAL_RESULTS.md](docs/ANALYTICAL_RESULTS.md).
These checks calibrate the *machinery* (does the code compute what it's
defined to compute), not the *geometric interpretation* — none of the
four states models a curved bulk geometry in the AdS/CFT sense; see
[docs/ROADMAP.md](docs/ROADMAP.md) for what a stronger calibration (e.g.
against a HaPPY code) would need.

## What's implemented (and what isn't)

| Phase from the original proposal | Status |
|---|---|
| Graph + tensor-network state construction | done |
| Entanglement entropy / mutual information | done |
| `K_v` curvature observable | done |
| Analytical calibration against known entanglement structure | done (v2) — see above |
| Local quench + causal (matching-based) evolution | done |
| Propagation / lightcone measurement, control vs. quenched | done, with a fitted velocity + causal-bound comparison (v2) |
| Statistics over many seeds/topologies | done at 100-seed/300-run scale (v2), with hypothesis tests |
| Pilot validation on real quantum hardware | done — two independent pilots, see below |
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
  graphs.py            graph generators (ring, square/hex lattice, tree, Erdos-Renyi, random regular)
  states.py            NetworkState: one qubit per node, gate application
  linalg.py            statevector gate application, Haar-random unitaries, partial trace
  entropy.py           von Neumann entropy, mutual information
  curvature.py         ball entropy profiles, K_v, curvature_map
  dynamics.py          local quench, causal brickwork evolution, propagation_experiment
  canonical_states.py  product/Bell/GHZ/W state constructors (v2, for analytical calibration)
scripts/
  run_experiment.py            CLI: build a graph, run the propagation experiment, save CSV + plots
  plot_curvature_maps.py       (v2) regenerate the curvature-map figure with a continuous colorbar
  analyze_propagation_front.py (v2) fit the propagation front's velocity, threshold sensitivity, causal-bound comparison
  run_statistics_campaign.py   (v2) 100-seed/topology statistics + KS tests + size-scaling regression
tests/                pytest suite, 28 tests (entropy sanity checks, unitary invariance, reproducibility, analytical calibration)
results/              CSV data + PNG plots from example runs
ibm_validation/        optional: translate + verify + run the same experiment on real IBM Quantum hardware (two pilots)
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

# v2 additions:
python scripts/plot_curvature_maps.py --seed 0
python scripts/analyze_propagation_front.py --topology ring --size 16 --seed 0 --n-steps 10
python scripts/run_statistics_campaign.py --n-seeds 100 --size-scaling-seeds 50   # takes a few minutes
```

Each `run_experiment.py` run writes `results/propagation_<tag>.csv` (raw
`{step, node, distance, delta_K}` records) and
`results/propagation_<tag>.png` (mean `|delta_K|` vs. distance per
timestep, and an "effective propagation front" vs. step). Full flag
reference: [docs/RUNNING_EXPERIMENTS.md](docs/RUNNING_EXPERIMENTS.md).

## Example result

On a 16-node ring (`results/propagation_ring_large.png`), the maximum
distance at which the quenched trajectory measurably diverges from the
control grows outward from the source. Fitting this directly (v2, see
`scripts/analyze_propagation_front.py`) gives an effective velocity of
0.29–0.44 hops/step depending on threshold choice, well below the
circuit's exact causal bound of 1 hop/step — a finite, sub-maximal
propagation front, consistent with (though not proof of) a
Lieb-Robinson-style bounded velocity for the spread of the
entropic-curvature perturbation.

## Hybrid validation on real IBM Quantum hardware

`ibm_validation/` translates the exact same control/quenched trajectory
that `entcurv.dynamics.propagation_experiment` runs into Qiskit circuits
and executes them on real IBM Quantum hardware. v2 adds a second,
stronger pilot alongside the original.

**Observable substitution, stated plainly:** the free IBM Quantum plan
grants 10 QPU-minutes/month. Reconstructing `K_v` on hardware would
require full state tomography of each ball `B_v(r)` — exponentially many
measurement settings — which is not affordable at that budget even for
tiny subsystems. Neither pilot below measures `K_v` itself; each closes
part of that gap differently.

### Pilot 1: `⟨Z_v⟩` proxy signal

Measures the much cheaper per-node `⟨Z_v⟩` (a single measurement
setting) as a proxy for "how far did the local quench's measurable
effect spread by step t." Not an entropy of any kind — see
[docs/IBM_QUANTUM_VALIDATION.md](docs/IBM_QUANTUM_VALIDATION.md).

```bash
python -m ibm_validation.local_check          # free, local
python -m ibm_validation.noisy_rehearsal      # free, local
python -c "from ibm_validation.submit_real import submit; submit(confirm=True)"
```

**Result** (5-node ring, seed 42, job `d9roetfpemts73cssj00` on
`ibm_marrakesh`, 2026-08-08): **7 seconds of QPU time**; mean
`|⟨Z_v⟩_hardware - ⟨Z_v⟩_ideal| = 0.050`; the propagation *signal*
survives noise at **Pearson r = 0.945** across all (node, step) pairs.

### Pilot 2 (new in v2): two-copy Renyi-2 entropy

Measures an actual entropy — `Tr(ρ_A²)` (purity) of a small region, via
the destructive-SWAP-test protocol of Ekert et al. (2002), the same
technique used experimentally by Islam et al. (*Nature* 2015) to measure
Renyi-2 entropy of a subregion of a larger system. Verified exactly
against classical `Tr(ρ_A²)` (max error 0.0056 at 100k shots) before
being trusted on hardware. Full derivation:
[docs/RENYI2_PROTOCOL.md](docs/RENYI2_PROTOCOL.md).

```bash
python -m ibm_validation.local_check_renyi2       # free, local
python -m ibm_validation.noisy_rehearsal_renyi2   # free, local
python -c "from ibm_validation.submit_renyi2_real import submit; submit(confirm=True)"
```

**Result** (5-node ring, seed 39 — chosen for a large ideal signal, job
`d9s0ed9dsedc73ah73g0` on `ibm_fez`, 2026-08-08): **11 seconds of QPU
time**; the hardware run correctly places the signal transition at the
right step and correlates with the ideal prediction at **Pearson
r = 0.970** (n=4 steps), from a genuine Renyi-2 entropy measurement
rather than a proxy observable — though the measured magnitude is
compressed relative to ideal, consistent with depolarizing noise.

Both pilots are single-seed, single-topology feasibility demonstrations,
not systematic hardware studies — see
[docs/IBM_QUANTUM_VALIDATION.md](docs/IBM_QUANTUM_VALIDATION.md) and
[docs/RENYI2_PROTOCOL.md](docs/RENYI2_PROTOCOL.md) for what a systematic
version of either would need.

## Honest limitations

- System sizes are small (up to ~13-18 qubits) because the classical
  results run on CPU-only, ~15 GB RAM hardware with exact diagonalization.
  This is a toy model in the literal sense.
- `K_v` is a *definition*, motivated by analogy to a discrete Laplacian
  of entropy; v2 checks it against four canonical states with known
  entanglement structure (not, notably, against a state with known *bulk
  geometry*), so nothing here establishes it equals, or is proportional
  to, any curvature of physical spacetime.
- No wave/diffusion equation for `K_v` has been fit or tested — the repo
  produces the raw propagation data needed to attempt that, but the
  ansatz-fitting step (Phase 5 of the original proposal) is future work.
- The propagation front's fitted velocity is threshold-dependent on a
  single seed (stable at low thresholds, noise-dominated at high ones);
  the 300-run size-scaling study finds a statistically significant but
  practically small ($R^2=0.019$) size-dependence, refining rather than
  confirming the "approximately size-independent" v1 claim.
- Neither hardware pilot measures `K_v`'s own von Neumann entropy: Pilot
  1 measures a non-entropy proxy, Pilot 2 measures a genuine but
  differently-indexed (Renyi-2) entropy. Both are single-seed,
  single-topology, with no error mitigation applied, and Pilot 2's
  correlation is computed from only 4 steps.
- One of the paper's figures/tables (bond-dimension truncation) doesn't
  currently have a committed reproduction script in this repo — see
  [docs/REPRODUCING_THE_PAPER.md](docs/REPRODUCING_THE_PAPER.md) for
  details, and [docs/ROADMAP.md](docs/ROADMAP.md) for what's needed.

## Citation

```bibtex
@software{lopez_preciado_entcurv_2026,
  author  = {López Preciado, Elian Alfonso},
  title   = {entcurv: An Entropic Curvature Observable on Graph-Supported Quantum States},
  year    = {2026},
  version = {2.0.0},
  url     = {https://github.com/elianalfonsolopezpreciado/entcurv}
}
```

See [CITATION.cff](CITATION.cff) (GitHub renders a "Cite this repository"
button from it automatically).

## License

[MIT](LICENSE) — free to use, modify, and redistribute, for any purpose,
with attribution. See [LICENSE](LICENSE) for the full text.
