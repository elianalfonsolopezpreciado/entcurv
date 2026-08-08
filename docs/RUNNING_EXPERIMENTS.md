# Running experiments

## The CLI: `scripts/run_experiment.py`

```
usage: run_experiment.py [-h] [--topology {ring,square,hex,tree,er,regular}]
                          [--size SIZE] [--rows ROWS] [--cols COLS]
                          [--depth DEPTH] [--p P] [--degree DEGREE]
                          [--seed SEED] [--init-layers INIT_LAYERS]
                          [--n-steps N_STEPS]
                          [--curvature-radius CURVATURE_RADIUS]
                          [--source SOURCE] [--tag TAG]
```

| Flag | Default | Meaning |
|---|---|---|
| `--topology` | `ring` | One of `ring`, `square`, `hex`, `tree`, `er`, `regular`. |
| `--size` | `10` | Node count, for `ring` / `er` / `regular`. |
| `--rows`, `--cols` | `3`, `4` | For `square` / `hex`. |
| `--depth` | `3` | Tree depth, for `tree`. |
| `--p` | `0.25` | Edge probability, for `er` (Erdős–Rényi). |
| `--degree` | `3` | Node degree, for `regular`. |
| `--seed` | `0` | Master seed — the entire run is deterministic from this integer (see PHYSICS_MODEL.md §7). |
| `--init-layers` | `2` | How many Haar-random entangling layers to apply before the quench/evolution starts. More layers = more initial entanglement. |
| `--n-steps` | `6` | Number of brickwork evolution steps after the quench. |
| `--curvature-radius` | `1` | The `r` in `K_v(r)`; must be `>= 1`. Larger `r` needs larger balls, so it interacts with `MAX_SUBSYSTEM_QUBITS = 13`. |
| `--source` | graph's node `0` | Which node receives the quench. |
| `--tag` | topology name | Output filename tag: writes `results/propagation_<tag>.{csv,png}`. |

### Example commands

```bash
# The paper's main illustrative run (Figure: propagation_ring_large)
python scripts/run_experiment.py --topology ring --size 16 --seed 0 --n-steps 10 --tag ring_large

# Square lattice
python scripts/run_experiment.py --topology square --rows 4 --cols 4 --seed 1

# Binary tree
python scripts/run_experiment.py --topology tree --depth 3 --seed 2

# Erdos-Renyi random graph
python scripts/run_experiment.py --topology er --size 12 --p 0.3 --seed 3

# Random d-regular graph
python scripts/run_experiment.py --topology regular --size 12 --degree 3 --seed 4

# Larger curvature radius (needs bigger balls -- watch MAX_SUBSYSTEM_QUBITS)
python scripts/run_experiment.py --topology ring --size 12 --curvature-radius 2 --seed 0
```

### Output format

`results/propagation_<tag>.csv` — one row per `(step, node)`:

| column | meaning |
|---|---|
| `step` | evolution step, `0..n_steps` |
| `node` | graph node |
| `distance` | graph distance from `node` to the quench source |
| `delta_K` | `abs(K_v^quenched(step) - K_v^control(step))` |

`results/propagation_<tag>.png` — two panels:
1. mean `|delta_K|` vs. graph distance, one line per evolution step
   (darker = earlier, per `viridis` colormap)
2. the "propagation front" (max distance where `delta_K` exceeds 5% of
   the run's peak value) vs. step

### Sizing guidance

Runtime and memory are dominated by `MAX_SUBSYSTEM_QUBITS = 13` (ball
diagonalization), not `MAX_NETWORK_QUBITS = 18` (full statevector) — see
[ARCHITECTURE.md](ARCHITECTURE.md). In practice:

- `--size` up to ~16–18 for `ring` runs in a few seconds to low minutes
  on a laptop.
- Higher-degree topologies (`square`, `regular` with high `--degree`,
  dense `er`) hit the ball-size cap sooner, because a radius-`(r+1)` ball
  around a high-degree node covers more nodes for the same `r`. If you
  see curvature maps with fewer nodes than the graph has, that's
  `curvature_map` silently (and correctly) omitting over-cap nodes, not
  a bug.
- `--curvature-radius 2` roughly squares the ball sizes involved versus
  `--curvature-radius 1` on most topologies — expect to need a
  correspondingly smaller `--size` to stay under the cap.

## Running the test suite

```bash
pytest tests/ -v
```

21 tests, well under a second, covering entropy sanity checks (product
states, Bell pairs, GHZ states), the unitary-invariance property that
`propagation_experiment` depends on, graph generator correctness, and
end-to-end reproducibility from a seed. See
[TESTING.md](TESTING.md) for what each test file checks and why.

## Regenerating the paper's figures and tables

See [REPRODUCING_THE_PAPER.md](REPRODUCING_THE_PAPER.md) — it maps every
figure and table in `paper_latex_source/paper/paper.tex` to the exact
command (or, for the statistics/size-scaling/bond-dimension studies that
aren't single CLI invocations, the exact procedure) that produced it.

## Running the real-hardware validation pipeline

See [IBM_QUANTUM_VALIDATION.md](IBM_QUANTUM_VALIDATION.md). Short version:
the first two stages (`ibm_validation.local_check`,
`ibm_validation.noisy_rehearsal`) are free and local; only
`ibm_validation.submit_real.submit(confirm=True)` touches real hardware
and your monthly QPU-time quota.
