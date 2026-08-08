# Reproducing the paper's figures and tables

This maps every figure/table in `paper_latex_source/paper/paper.tex` to
what actually produced it, with an exact command where one exists. We'd
rather tell you plainly where a reproduction script is *not* currently in
this repository than imply a command works when it doesn't.

## Section 6: real-hardware validation (fully reproducible, at a cost)

**Figure 6** (`ibm_hardware_validation.png`), and the numbers quoted in
Section 6.5 (mean absolute error 0.050, Pearson `r=0.945`, 7 seconds of
QPU time): the exact pipeline is in `ibm_validation/`, documented in
[IBM_QUANTUM_VALIDATION.md](IBM_QUANTUM_VALIDATION.md). Stages 1–2 are
free and reproduce exactly; **stage 3 (the real-hardware submission)
cannot be bit-reproduced** — a real device's calibration drifts between
runs, so a fresh submission with the identical seed and circuits will
land on a different (though, if the device and pipeline are both
healthy, qualitatively similar) result. The specific numbers in the
paper are tied to job `d9roetfpemts73cssj00` on `ibm_marrakesh`
(2026-08-08) and are not expected to reproduce exactly on a rerun.

```bash
python -m ibm_validation.local_check
python -m ibm_validation.noisy_rehearsal
python -c "from ibm_validation.submit_real import submit; submit(confirm=True)"
python -m ibm_validation.make_paper_figure ibm_quantum_results/<your_new_csv>
```

## Sections 2–4: model definition, no figures

No figures in these sections; they define the graph/state construction
(`entcurv/graphs.py`, `entcurv/states.py`), the entropy calculation
(`entcurv/entropy.py`), the `K_v` observable (`entcurv/curvature.py`),
and the dynamics (`entcurv/dynamics.py`) — all directly readable in the
package itself, cross-referenced in [PHYSICS_MODEL.md](PHYSICS_MODEL.md).

## Section 5: numerical results

### Figure: curvature maps (16-node ring, 4x4 square lattice)

**Not currently reproducible from a script in this repository.** The
underlying data (a `curvature_map(state, r=1)` call on a ring and on a
square lattice after two entangling layers) is fully within
`entcurv`'s public API — see the snippet below for the closest
equivalent — but the exact plotting code that produced
`figures/curvature_map_ring.png` / `figures/curvature_map_square.png`
(a graph-layout visualization with node color mapped to `K_v`) was not
committed to this repository. This is a known gap; see the note at the
bottom of this document.

```python
from entcurv.graphs import ring, square_lattice
from entcurv.states import NetworkState
from entcurv.curvature import curvature_map
import numpy as np

g = ring(16)
state = NetworkState(g)
state.entangle_along_edges(np.random.default_rng(0), layers=2)
kmap = curvature_map(state, r=1)
print(kmap)  # {node: K_v}, min/mean/max reported in the paper's text
```

### Figure + Table: propagation front on a 16-node ring

**Reproducible directly:**

```bash
python scripts/run_experiment.py --topology ring --size 16 --seed 0 --n-steps 10 --tag ring_large
```

Produces `results/propagation_ring_large.csv` and
`results/propagation_ring_large.png`, matching
`figures/propagation_ring_large.png` referenced in the paper.

### Table + Figure: size dependence (rings, N=8..18)

**Not currently reproducible from a single script.** This is a sweep of
`propagation_experiment` (or equivalently, repeated
`scripts/run_experiment.py` invocations) over `--size in {8,10,12,14,16,18}`
with a matched seed and initial conditions, followed by extracting the
"propagation front" (max distance where `delta_K` exceeds 5% of that
run's peak) at each step for each size, and aggregating into
`figures/size_scaling.png` / Table 2. `scripts/run_experiment.py` computes
the same front-extraction logic internally (`make_plots`) but only for a
single run at a time, not as a size sweep. The closest reproduction is
running the CLI once per size and comparing the resulting
`propagation_<tag>.csv` files' `delta_K` columns using the same
5%-of-peak threshold logic in `scripts/run_experiment.py`'s `make_plots`.

### Table + Figure: bond-dimension dependence

**Not implemented in this repository at all.** This experiment
(entropy recoverable at bond dimension `chi` via the optimal rank-`chi`
Eckart–Young approximation of the exact reduced state, at the midpoint
cut of a 12-qubit open chain, across circuit depths) requires computing
a truncated-SVD approximation of a bipartition's Schmidt decomposition —
there is no `chi`/bond-dimension-truncation code anywhere under
`entcurv/`. The paper's Section 4.5 (`subsec:exact-choice`) explains why
a general bond-dimension-limited backend was scoped out of this project;
this specific 1D-chain experiment was evidently run as separate,
uncommitted code. See the note below.

### Figure: statistics across many networks (20 seeds x 3 topologies)

**Not currently reproducible from a single script.** A loop over 20
seeds for each of a 12-node ring, a 3x3 square lattice, and a 10-node
Erdos-Renyi graph (`p=0.3`), aggregating the propagation front's mean and
standard deviation per step. Equivalent to calling
`entcurv.dynamics.propagation_experiment` directly in a loop (rather than
through the CLI, to avoid 60 separate file writes) and aggregating with
`pandas`/`numpy`, but that aggregation script was not committed.

## Honest gap: figures without a committed reproduction script

Four of the paper's numerical results (curvature maps, size-dependence
sweep, bond-dimension truncation, and the multi-seed statistics summary)
were produced by code that is not currently part of this repository. The
underlying `entcurv` primitives they're built from (`curvature_map`,
`propagation_experiment`, `entropy_of_subset`) are all here and tested,
but the analysis/sweep/plotting scripts that turned repeated calls to
those primitives into the specific figures in the paper were not saved
alongside the library code. If you're picking this project up: writing
those four scripts (most straightforwardly as `scripts/` additions
following the same CLI pattern as `run_experiment.py`) and committing
them is the single highest-value contribution toward making the paper's
"all code and numerical experiments are reproducible" claim fully true
rather than true for two of six figures/tables. See
[ROADMAP.md](ROADMAP.md).
