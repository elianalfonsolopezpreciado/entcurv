# entcurv — An Entropic Curvature Observable on Graph-Supported Quantum States

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](docs/INSTALL.md)
[![Tests: 32 passing](https://img.shields.io/badge/tests-32%20passing-brightgreen.svg)](docs/TESTING.md)
[![v2.0.0](https://img.shields.io/badge/version-v2.0.0-blueviolet.svg)](https://github.com/elianalfonsolopezpreciado/entcurv/releases/tag/v2.0.0)

A small, exactly-computable toy model exploring whether a notion of
**effective curvature** can be defined from the entanglement structure of
a quantum state living on a graph, and whether local perturbations to that
entanglement propagate through the graph the way a signal inside a
lightcone would — calibrated analytically against known entanglement
structure (including an independently-derived CFT scaling law), and
validated with two pilots on real IBM Quantum hardware.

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

## Quick start

```bash
git clone https://github.com/elianalfonsolopezpreciado/entcurv.git
cd entcurv
python3 -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt

pytest tests/ -v                                       # 32 passed, ~25s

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
| [docs/ANALYTICAL_RESULTS.md](docs/ANALYTICAL_RESULTS.md) | Closed-form $K_v$ derivations for product/Bell/GHZ/W states, and the critical-chain/CFT calibration, all with proofs |
| [docs/API_REFERENCE.md](docs/API_REFERENCE.md) | Every public function/class in `entcurv/` and `ibm_validation/`, signatures and semantics |
| [docs/RUNNING_EXPERIMENTS.md](docs/RUNNING_EXPERIMENTS.md) | Full CLI flag reference, output format, sizing guidance |
| [docs/IBM_QUANTUM_VALIDATION.md](docs/IBM_QUANTUM_VALIDATION.md) | The `⟨Z_v⟩`-proxy hardware pilot in full detail: what it measures and why, the qubit-ordering bug we found and fixed, budget management |
| [docs/RENYI2_PROTOCOL.md](docs/RENYI2_PROTOCOL.md) | The two-copy Renyi-2 hardware pilot: the destructive-SWAP-test protocol, its derivation, and its pre-hardware verification |
| [docs/TESTING.md](docs/TESTING.md) | What every one of the 32 tests checks, and why each one exists |
| [docs/REPRODUCING_THE_PAPER.md](docs/REPRODUCING_THE_PAPER.md) | Every figure/table in the paper mapped to the command that produced it |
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
a physical claim — and one checked against independently derived
closed-form answers on several states (see below) rather than only
against its own empirical behavior.

The dynamical question: if you locally perturb the entanglement near a
node and let the system evolve under local (nearest-neighbor-on-the-graph)
unitary gates, does the resulting change in `K_v` spread through the graph
with a finite, roughly constant velocity — the entanglement-theoretic
analogue of a Lieb-Robinson bound / effective lightcone? See
[docs/PHYSICS_MODEL.md](docs/PHYSICS_MODEL.md) for the full derivation
chain from this definition down to the code.

## Analytical calibration

Before trusting `K_v`'s empirical behavior on random circuits, we derive
its exact value on states with independently known entanglement
structure and check the simulation matches:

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
- **Critical Ising chain** (exact ground state, not a MERA approximation):
  `K_v` matches the independently-derived Calabrese-Cardy CFT
  entanglement-scaling law to within finite-size corrections that shrink
  (as a power law close to `1/N`) as chain length grows, and is uniform
  and negative across the chain's translation-invariant bulk. That
  negative sign matches the sign of the negative Ricci curvature `AdS_3`
  carries under the Brown-Henneaux relation any 2D CFT's interval-entropy
  formula formally corresponds to — a non-trivial sign-convention check,
  though not a claim that Ising is holographic in the stronger
  weakly-curved-dual sense. The strongest calibration here, though still
  short of a test against a state with known *curved* bulk geometry (e.g.
  a HaPPY code).

```bash
pytest tests/test_analytical.py tests/test_critical_chain.py -v
python scripts/critical_chain_calibration.py   # regenerates the CFT-comparison figure
```

Full derivations: [docs/ANALYTICAL_RESULTS.md](docs/ANALYTICAL_RESULTS.md).
The first four checks calibrate the *machinery* (does the code compute
what it's defined to compute); the critical-chain check goes further and
calibrates against a genuine, independently-derived physics prediction.
See [docs/ROADMAP.md](docs/ROADMAP.md) for what a HaPPY-code-level test
against curved bulk geometry would still need.

## What's implemented (and what isn't)

| Phase from the original proposal | Status |
|---|---|
| Graph + tensor-network state construction | done |
| Entanglement entropy / mutual information | done |
| `K_v` curvature observable | done |
| Analytical calibration against known entanglement structure | done — see above |
| Calibration against a known CFT entanglement-scaling law | done — see above |
| Local quench + causal (matching-based) evolution | done |
| Propagation / lightcone measurement, control vs. quenched | done, with a fitted velocity + causal-bound comparison |
| Statistics over many seeds/topologies | done at 100-seed/300-run scale, with hypothesis tests |
| Bond-dimension truncation (1D chain) | done, direct SVD truncation |
| Pilot validation on real quantum hardware | done — two independent pilots, see below |
| Fitting a discrete wave/diffusion equation for `K_v` | **not implemented** — left as a follow-up once more propagation data exists |
| General bond-dimension-limited contraction engine (MPS/PEPS/MERA/HaPPY, arbitrary graphs) | **not implemented** — see [docs/ROADMAP.md](docs/ROADMAP.md) |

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
the cap rather than crashing. A small, direct SVD truncation for a 1D
chain is implemented (`scripts/bond_dimension_experiment.py`); a general
bond-dimension-limited contraction *engine* for arbitrary graphs
(`quimb`-backed or otherwise), or a GPU-accelerated exact backend to
raise these caps directly, are both natural next steps — see
[docs/ROADMAP.md](docs/ROADMAP.md).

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
  graphs.py            graph generators (ring, path, square/hex lattice, tree, Erdos-Renyi, random regular)
  states.py            NetworkState: one qubit per node, gate application
  linalg.py            statevector gate application, Haar-random unitaries, partial trace
  entropy.py           von Neumann entropy, mutual information
  curvature.py         ball entropy profiles, K_v, curvature_map
  dynamics.py          local quench, causal brickwork evolution, propagation_experiment
  canonical_states.py  product/Bell/GHZ/W state constructors, for analytical calibration
  critical_chain.py    exact critical transverse-field Ising ground state, for CFT calibration
scripts/
  run_experiment.py              CLI: build a graph, run the propagation experiment, save CSV + plots
  plot_curvature_maps.py         regenerate the curvature-map figure with a continuous colorbar
  analyze_propagation_front.py   fit the propagation front's velocity, threshold sensitivity, causal-bound comparison
  run_statistics_campaign.py     100-seed/topology statistics + KS tests + size-scaling regression
  critical_chain_calibration.py  central-charge fit + K_v-vs-CFT comparison
  bond_dimension_experiment.py   direct SVD bond-dimension truncation, open 1D chain
tests/                pytest suite, 32 tests (entropy sanity checks, unitary invariance, reproducibility, analytical + CFT calibration)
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

python scripts/plot_curvature_maps.py --seed 0
python scripts/analyze_propagation_front.py --topology ring --size 16 --seed 0 --n-steps 10
python scripts/run_statistics_campaign.py --n-seeds 100 --size-scaling-seeds 50   # takes a few minutes
python scripts/critical_chain_calibration.py
python scripts/bond_dimension_experiment.py
```

Each `run_experiment.py` run writes `results/propagation_<tag>.csv` (raw
`{step, node, distance, delta_K}` records) and
`results/propagation_<tag>.png` (mean `|delta_K|` vs. distance per
timestep, and an "effective propagation front" vs. step). Full flag
reference: [docs/RUNNING_EXPERIMENTS.md](docs/RUNNING_EXPERIMENTS.md).

## Example result

On a 16-node ring (`results/propagation_ring_large.png`), the maximum
distance at which the quenched trajectory measurably diverges from the
control grows outward from the source. Fitting this directly (see
`scripts/analyze_propagation_front.py`) gives an effective velocity of
0.29–0.44 hops/step depending on threshold choice, well below the
circuit's exact causal bound of 1 hop/step — a finite, sub-maximal
propagation front, consistent with (though not proof of) a
Lieb-Robinson-style bounded velocity for the spread of the
entropic-curvature perturbation.

## Hybrid validation on real IBM Quantum hardware

`ibm_validation/` translates the exact same control/quenched trajectory
that `entcurv.dynamics.propagation_experiment` runs into Qiskit circuits
and executes them on real IBM Quantum hardware, via two independent
pilots.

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

**Single-seed result** (5-node ring, seed 42, job `d9roetfpemts73cssj00`
on `ibm_marrakesh`, 2026-08-08): **7 seconds of QPU time**; mean
`|⟨Z_v⟩_hardware - ⟨Z_v⟩_ideal| = 0.050`; the propagation *signal*
survives noise at **Pearson r = 0.945** across all 20 (node, step) pairs.

**Does that hold up across seeds? We checked — and unlike Pilot 2, it
does, cleanly.** Same pre-registration discipline: acceptance rule
(`max |ideal Δ⟨Z_v⟩| > 0.15`) fixed before touching hardware, using only
free classical simulation. All 20 of the first 20 seeds tried (0–19)
passed, so no filtering was needed. All 160 circuits were batched into
one job (`d9stjkopdb6s73e6f9d0` on `ibm_marrakesh`, 2026-08-10, **90
seconds of QPU time**).

| | Single seed (42) | 20-seed replication |
|---|---|---|
| Correlation, per seed (n=20 each) | r=0.945 | **mean r=0.969, std. 0.024** — every seed above r=0.88 |
| Correlation, pooled (n=400) | — | **r=0.980** |
| Correlation, large-signal points only (n=131) | — | **r=0.991** — higher, not lower, than pooled |
| Compression factor (real/ideal slope) | — | mean 0.857, std. 0.066 |

```bash
python -c "from ibm_validation.submit_z_multiseed import verify_preregistration, PREREGISTERED_SEEDS; assert verify_preregistration() == PREREGISTERED_SEEDS"
python -c "from ibm_validation.submit_z_multiseed import submit; submit(confirm=True)"
```

Full write-up, including why Pilot 1 replicates so much more cleanly
than Pilot 2: [docs/IBM_QUANTUM_VALIDATION.md](docs/IBM_QUANTUM_VALIDATION.md) §6.

### Pilot 2: two-copy Renyi-2 entropy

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

**Single-seed result** (5-node ring, seed 39 — chosen for a large ideal
signal, job `d9s0ed9dsedc73ah73g0` on `ibm_fez`, 2026-08-08): **11
seconds of QPU time**; the hardware run places the signal transition at
exactly the predicted step ($t{=}2$) and reproduces its magnitude to
within a compression factor of ≈0.44×. We deliberately did **not** report
a Pearson correlation here — with only 4 steps, any reasonably-ordered
pair of curves produces a large correlation coefficient by construction.

**Does that clean result generalize? We checked, honestly — it partially
does.** A single seed can't distinguish "this protocol works" from "this
seed got lucky," so we ran a **pre-registered 20-seed replication**: the
acceptance rule (seed range 0–199, accept if ideal signal `>0.10`) was
fixed *before* touching hardware, using only free classical simulation.
It accepted exactly 20 seeds; all 160 circuits were batched into one job
(`d9siudvpemts73ctpk6g` on `ibm_marrakesh`, 2026-08-09, **90 seconds of
QPU time**). The result is real, but more modest than the single seed
suggested:

| | Single seed (39) | 20-seed replication |
|---|---|---|
| Peak-timing match | exact | **11/20 (55%)** — above the 25% chance rate, not "always" |
| Compression factor | 0.44× | **mean 0.52, std. 0.31** — spread nearly as large as the mean |
| Correlation (signal steps) | not computable (n=4) | **r=0.41, p=0.008, n=40** — real, significant, moderate |

We report this as a net improvement to the paper's evidentiary standard,
not a retraction: an anecdote explicitly flagged as too small to support
a correlation statistic has been replaced by an actual effect-size
estimate, obtained from a rule fixed before seeing any real-hardware
data. Full write-up: [docs/RENYI2_PROTOCOL.md](docs/RENYI2_PROTOCOL.md).

```bash
python -c "from ibm_validation.submit_renyi2_multiseed import verify_preregistration, PREREGISTERED_SEEDS; assert verify_preregistration() == PREREGISTERED_SEEDS"
python -c "from ibm_validation.submit_renyi2_multiseed import submit; submit(confirm=True)"
```

Extending either pilot's pre-registered-replication treatment to more
topologies and system sizes is noted in [docs/ROADMAP.md](docs/ROADMAP.md).

## Honest limitations

- System sizes are small (up to ~13-18 qubits) because the classical
  results run on CPU-only, ~15 GB RAM hardware with exact diagonalization.
  This is a toy model in the literal sense.
- `K_v` is a *definition*, motivated by analogy to a discrete Laplacian
  of entropy; we check it against several states with known entanglement
  structure, including one with an independently-derived CFT scaling law,
  but not, notably, against a state with known *curved bulk geometry* —
  nothing here establishes `K_v` equals, or is proportional to, any
  curvature of physical spacetime.
- No wave/diffusion equation for `K_v` has been fit or tested — the repo
  produces the raw propagation data needed to attempt that, but the
  ansatz-fitting step (Phase 5 of the original proposal) is future work.
- The propagation front's fitted velocity is threshold-dependent on a
  single seed (stable at low thresholds, noise-dominated at high ones);
  a 300-run size-scaling study finds a statistically significant but
  practically small ($R^2=0.019$) size-dependence — an approximate, not
  exact, size-independence.
- Neither hardware pilot measures `K_v`'s own von Neumann entropy: Pilot
  1 measures a non-entropy proxy, Pilot 2 measures a genuine but
  differently-indexed (Renyi-2) entropy. Both are confined to a single
  small topology, with no error mitigation applied. Both pilots now have
  a pre-registered 20-seed replication, and the two tell different
  stories: Pilot 1's holds up tightly (per-seed `r=0.969±0.024`, every
  seed above `r=0.88`); Pilot 2's shows a real but moderate effect
  (`r=0.41`, `p=0.008`) with substantial seed-to-seed variability (55%
  peak-timing match; compression factor `0.52±0.31`) — weaker than its
  original single-seed result suggested.
- No general bond-dimension-limited contraction *engine* exists for
  arbitrary graphs (only a direct SVD truncation for a 1D chain) — see
  [docs/ROADMAP.md](docs/ROADMAP.md).

## What changed between v1 and v2

The [v1.0.0](https://github.com/elianalfonsolopezpreciado/entcurv/releases/tag/v1.0.0)
release was reviewed and found wanting on several specific, technical
points. v2 addresses each directly rather than superficially — everything
described in this README above already reflects the v2 state; this table
is a record of what changed and why, for anyone comparing the two:

| v1 gap | v2 fix |
|---|---|
| Title implied a real tensor-network implementation | Retitled to describe what's actually built: an entropic curvature observable on graph-supported quantum states |
| $K_v$ never checked against known entanglement structure | New [analytical calibration](docs/ANALYTICAL_RESULTS.md): 4 canonical states (product, Bell pair, GHZ, W) with closed-form $K_v$, plus a critical Ising chain calibrated against the independently-derived Calabrese-Cardy CFT formula |
| Propagation front read off one arbitrary 5% threshold | Front now **fit** with an error bar, checked across 4 thresholds, compared to the circuit's *exact* causal bound |
| 20 seeds, no hypothesis testing | 100 seeds/topology + a 300-run size-scaling sweep, with a Kolmogorov–Smirnov test and a slope-vs-$N$ regression ($p$-value, $R^2$); the "size-independent" claim itself refined to match what the data actually shows (weak, bounded, statistically detectable dependence) |
| Hardware pilot measured a non-entropy proxy ($\langle Z_v\rangle$) | New second pilot measures an actual **Renyi-2 entropy** via a two-copy destructive-SWAP-test protocol, verified exactly before touching hardware |
| A 4-step hardware pilot reported a Pearson correlation as if it were a meaningful effect size | Replaced with the two claims the data actually supports: exact transition timing and a consistent magnitude-compression factor |
| Thin literature review | 10 new, individually verified citations, woven into the introduction's discussion, not just appended to the bibliography |
| Discrete, low-color curvature-map figures | Regenerated with continuous colorbars (in bits) |
| 4 of 6 paper figures had no committed reproduction script | Down to 0 — see [docs/REPRODUCING_THE_PAPER.md](docs/REPRODUCING_THE_PAPER.md) |
| No calibration against any independently-known physics prediction | Added the critical-chain/CFT calibration (above) — the strongest check in the paper, though still short of a curved-bulk-geometry (HaPPY-code) test, which remains open |

Full diff in the [v2.0.0 release notes](https://github.com/elianalfonsolopezpreciado/entcurv/releases/tag/v2.0.0).
v1.0.0 remains tagged for reference.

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
