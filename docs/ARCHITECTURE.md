# Architecture

This document describes how the pieces of the repository fit together:
which module depends on which, what a full run actually does step by
step, and where the hard size limits come from. For the physics/math
behind each step, see [PHYSICS_MODEL.md](PHYSICS_MODEL.md). For a
function-by-function reference, see [API_REFERENCE.md](API_REFERENCE.md).

## Repository layout

```
entcurv_project/
├── entcurv/                 the core physics package (pure NumPy + NetworkX)
│   ├── __init__.py
│   ├── graphs.py             graph generators (ring, square, hex, tree, ER, regular)
│   ├── states.py             NetworkState: one qubit per graph node
│   ├── linalg.py             statevector gate application, Haar-random unitaries, partial trace
│   ├── entropy.py            von Neumann entropy, mutual information
│   ├── curvature.py          ball entropy profiles, K_v, curvature_map
│   └── dynamics.py           local quench, causal brickwork evolution, propagation_experiment
├── scripts/
│   └── run_experiment.py     CLI entry point: build a graph, run, save CSV + plots
├── tests/                    pytest suite (21 tests) covering every module above
├── results/                  CSV data + PNG plots from example CLI runs (checked in)
├── ibm_validation/           optional: translate + validate + run on real IBM Quantum hardware
│   ├── config.py              loads .env (IBM_QUANTUM_TOKEN), never logs it
│   ├── translate.py           entcurv gate sequence -> Qiskit QuantumCircuit
│   ├── reference.py           exact classical reference trajectory (Z_v, K_v) from the same gates
│   ├── local_check.py         free correctness check: Qiskit vs entcurv, exact + sampled
│   ├── noisy_rehearsal.py     free noise preview against a real-calibration fake backend
│   ├── submit_real.py         plan_job() / submit() against real IBM Quantum hardware
│   └── make_paper_figure.py   builds the Section 6 figure from a completed run's CSV
├── ibm_quantum_results/      raw CSV + PNG from real-hardware runs (checked in per-run)
├── paper_latex_source/       the paper itself (LaTeX source, figures, compiled PDF)
├── docs/                     you are here
├── requirements.txt
└── .env                       gitignored; holds IBM_QUANTUM_TOKEN (not present in the repo)
```

`entcurv/` has **zero dependency** on `ibm_validation/` or vice versa in
the sense that matters: `ibm_validation` imports from `entcurv` (it reuses
`entcurv.graphs`, `entcurv.dynamics.edge_matchings`,
`entcurv.linalg.haar_random_unitary`, `entcurv.curvature.curvature_map`,
`entcurv.states.NetworkState`), but nothing in `entcurv/`, `scripts/`, or
`tests/` imports Qiskit or anything from `ibm_validation/`. You can delete
`ibm_validation/` entirely and the classical model (and everything the
paper's Sections 2–5 report) is untouched.

## Data flow of one classical propagation experiment

This is what happens, module by module, when you run
`scripts/run_experiment.py --topology ring --size 16 --seed 0 --n-steps 10`:

1. **`entcurv.graphs.ring(16)`** builds a 16-node `networkx.Graph`
   (a cycle graph), relabeled to integer nodes `0..15`.
2. **`entcurv.dynamics.propagation_experiment(...)`** is the orchestrator.
   It:
   a. Splits the master `seed` into three independent sub-seeds
      (`init_seed`, `quench_seed`, `evolve_seed`) via one
      `np.random.default_rng(seed).integers(...)` call, so the whole run
      is deterministic from one integer.
   b. Builds the initial state: `entcurv.states.NetworkState(graph)`
      starts as `|0...0>` (via `entcurv.linalg.zero_state`), then
      `entangle_along_edges` applies one Haar-random `U(4)` gate
      (`entcurv.linalg.haar_random_unitary`) per graph edge, per layer,
      to build up entanglement that follows the graph topology.
   c. Clones the state into two independent trajectories,
      `control` and `quenched` (`NetworkState.copy()`, a cheap
      statevector copy).
   d. Applies **one** Haar-random single-qubit gate to `quenched` at the
      source node (`entcurv.dynamics.local_quench`) — this is the entire
      perturbation. It provably does not change any entropy yet (see
      PHYSICS_MODEL.md).
   e. Partitions the graph's edges into matchings
      (`entcurv.dynamics.edge_matchings`, via greedy coloring of the line
      graph) so that "one evolution step" is causally well-defined.
   f. For each step, applies the same matching's worth of Haar-random
      `U(4)` gates to *both* trajectories, from two `np.random.Generator`
      instances seeded identically (so the same literal random numbers
      are drawn for both), then computes
      `entcurv.curvature.curvature_map` for both and records
      `|K_v^quenched - K_v^control|` per node.
3. **`scripts/run_experiment.py`** collects the returned records into a
   `pandas.DataFrame`, writes it to `results/propagation_<tag>.csv`, and
   calls `make_plots` to render the two-panel summary PNG.

Every step above is exact linear algebra on a dense statevector
(`entcurv.linalg.apply_gate`) — there is no approximation, truncation, or
sampling anywhere in this path except the very last one (the "propagation
front" plot applies a 5%-of-peak threshold to `delta_K` for
visualization, which is a reporting choice, not a computation of the
underlying quantity).

## Where the hard size limits come from

Two constants in `entcurv/linalg.py` and `entcurv/states.py` gate
everything:

- `MAX_NETWORK_QUBITS = 18` (in `states.py`): the full statevector has
  `2**N` complex128 entries. At N=18 that's `2**18 * 16 bytes ≈ 4.2 MB` —
  cheap. `NetworkState.__init__` raises `ValueError` above this rather
  than allocating.
- `MAX_SUBSYSTEM_QUBITS = 13` (in `linalg.py`): computing an entropy
  requires diagonalizing a `2**k x 2**k` reduced density matrix
  (`entcurv.linalg.reduced_density_matrix` then
  `entcurv.entropy.von_neumann_entropy`). At k=13 that matrix alone is
  `2**13 * 2**13 * 16 bytes ≈ 1.1 GB`, with comparable scratch space
  needed by `numpy.linalg.eigvalsh`'s internals — this, not the full
  statevector, is the real ceiling on commodity hardware.
  `reduced_density_matrix` raises `ValueError` above this cap.
  `curvature.curvature_map` catches this at the ball-construction stage
  and silently *omits* (does not approximate) any node whose ball would
  exceed the cap, so a curvature map on a graph with high-degree nodes
  can legitimately have fewer entries than the graph has nodes.

Both are enforced by raising, never by silent truncation or
approximation — see [PHYSICS_MODEL.md](PHYSICS_MODEL.md) for why that
design choice matters (mixing exact and approximate values in the same
figure would be a correctness bug, not a performance tradeoff).

## Why `NetworkState.copy()` is cheap and safe

`NetworkState.copy()` uses `copy.copy(self)` (a shallow copy: `graph`,
`nodes`, `index` are shared by reference — they're never mutated after
construction) and then explicitly deep-copies only `psi` (`self.psi =
self.psi.copy()`). This is what makes the paired control/quenched
trajectory pattern in `propagation_experiment` cheap: two independent
statevectors, one shared (read-only) graph structure.

## Extension points

If you want to modify or extend the model, these are the natural seams:

- **New graph topology**: add a function to `entcurv/graphs.py` following
  the existing signature (`(...) -> nx.Graph`, nodes relabeled to
  consecutive integers via `_finalize`), and register it in
  `GENERATORS` if you want `scripts/run_experiment.py --topology <name>`
  to pick it up.
- **A different entangling-gate ensemble** (not Haar-random): swap out
  `haar_random_unitary` calls in `states.py` / `dynamics.py` for another
  sampler with the same signature (`(dim, rng) -> np.ndarray` unitary).
- **A bond-dimension-limited backend**: the natural seam is
  `entcurv.entropy.entropy_of_subset` — anything that computes an
  entropy-like quantity from a state and a node subset can be substituted
  there without touching `curvature.py` or `dynamics.py`. See the
  "bond-dimension dependence" experiment in the paper (Section 5) for a
  worked 1D-chain example of exactly this substitution.
- **Real quantum hardware**: see `ibm_validation/translate.py` for the
  pattern (capture the exact gate sequence once, replay it through both
  a classical reference and a hardware-executable circuit) if you want to
  extend the real-hardware pilot beyond the single ring/seed reported in
  the paper — see [IBM_QUANTUM_VALIDATION.md](IBM_QUANTUM_VALIDATION.md).
