# Reproducing the paper's figures and tables

This maps every figure/table in `paper_latex_source/paper/paper.tex` (v2)
to what actually produced it, with an exact command where one exists.
We'd rather tell you plainly where a reproduction script is *not*
currently in this repository than imply a command works when it doesn't.

**v2 update:** two of the four gaps identified in v1 of this document
are now closed (curvature maps, and the size-scaling/statistics figures)
— see the changelog at the bottom. Only the bond-dimension experiment
remains without a committed script.

## Section 5: analytical calibration (new in v2, fully reproducible)

Propositions 1–4 (product state, Bell pair, GHZ state, W state) and
every number quoted in Section 5 of the paper: `entcurv/canonical_states.py`
builds the four states; `tests/test_analytical.py` checks each against
its closed-form prediction. Full derivations:
[ANALYTICAL_RESULTS.md](ANALYTICAL_RESULTS.md).

```bash
pytest tests/test_analytical.py -v
```

## Section 6: numerical results

### Figure 1: curvature maps (16-node ring, 4x4 square lattice)

**Reproducible directly (closed in v2 — see changelog):**

```bash
python scripts/plot_curvature_maps.py --seed 0
```

Produces `paper_latex_source/paper/figures/curvature_maps_v2.png` and
prints the min/max/mean/std/degree-correlation numbers quoted in the
paper's Section 6.1.

### Figures 2–3: propagation front + threshold-sensitivity fit (16-node ring)

**Reproducible directly:**

```bash
python scripts/run_experiment.py --topology ring --size 16 --seed 0 --n-steps 10 --tag ring_large
python scripts/analyze_propagation_front.py --topology ring --size 16 --seed 0 --n-steps 10
```

The first command produces `results/propagation_ring_large.{csv,png}`
(Figure 2). The second produces `results/front_fit_ring16.{csv,png}`
(Figure 3) and prints the per-threshold velocity fits and the
exact-causal-bound comparison quoted in Section 6.2.

### Table 1 + Figure 4: size dependence (rings, N=8..18)

**Reproducible directly (closed in v2 — see changelog):**

```bash
python scripts/run_statistics_campaign.py --n-seeds 100 --size-scaling-seeds 50
```

Produces `results/size_scaling_v2_{raw,slopes}.csv`,
`results/size_scaling_v2_regression.txt` (the slope-vs-N regression:
$p$-value, $R^2$), and `results/size_scaling_v2.png`. This is a 300-run
sweep (50 seeds x 6 sizes); expect a few minutes.

### Table 2 + Figure 5: bond-dimension dependence

**Still not implemented in this repository.** This experiment (entropy
recoverable at bond dimension `chi` via the optimal rank-`chi`
Eckart–Young approximation of the exact reduced state, at the midpoint
cut of a 12-qubit open chain, across circuit depths) requires computing
a truncated-SVD approximation of a bipartition's Schmidt decomposition —
there is no `chi`/bond-dimension-truncation code anywhere under
`entcurv/`. The paper's Section 4.5 (`subsec:exact-choice`) explains why
a general bond-dimension-limited backend was scoped out of this project;
this specific 1D-chain experiment was evidently run as separate,
uncommitted code, in both v1 and v2. This is the one remaining item from
v1's four-item gap list — see [ROADMAP.md](ROADMAP.md) item 2.

### Figure 6: statistics across many networks (100 seeds x 3 topologies)

**Reproducible directly (closed in v2 — see changelog), same command as
size-scaling above** (`run_statistics_campaign.py` produces both in one
run): produces `results/statistics_v2_{raw,summary,ks_tests}.csv` and
`results/statistics_v2_summary.png`, including the Kolmogorov–Smirnov
test $p$-values quoted in Section 6.3.

## Section 7: hardware validation (reproducible in structure, not bit-for-bit)

**Pilot 1** (Figure 7; mean absolute error 0.050, Pearson `r=0.945`, 7s
QPU time): `ibm_validation/`, documented in
[IBM_QUANTUM_VALIDATION.md](IBM_QUANTUM_VALIDATION.md).

```bash
python -m ibm_validation.local_check
python -m ibm_validation.noisy_rehearsal
python -c "from ibm_validation.submit_real import submit; submit(confirm=True)"
python -m ibm_validation.make_paper_figure ibm_quantum_results/<your_new_csv>
```

**Pilot 2** (Figure 8; `r=0.970`, `n=4` steps, 11s QPU time, the two-copy
Renyi-2 protocol): `ibm_validation/renyi2.py` and
`ibm_validation/submit_renyi2_real.py`, documented in
[RENYI2_PROTOCOL.md](RENYI2_PROTOCOL.md).

```bash
python -m ibm_validation.local_check_renyi2
python -m ibm_validation.noisy_rehearsal_renyi2
python -c "from ibm_validation.submit_renyi2_real import submit; submit(confirm=True)"
```

Stages before the final real-hardware submission are free and reproduce
exactly for both pilots; **the real-hardware submission step cannot be
bit-reproduced for either** — a real device's calibration drifts between
runs, so a fresh submission with the identical seed and circuits will
land on a different (though, if the device and pipeline are both
healthy, qualitatively similar) result. The specific numbers in the
paper are tied to job `d9roetfpemts73cssj00` on `ibm_marrakesh` (Pilot 1)
and job `d9s0ed9dsedc73ah73g0` on `ibm_fez` (Pilot 2), both submitted
2026-08-08, and are not expected to reproduce exactly on a rerun.

## Sections 2–4: model definition, no figures

No figures in these sections; they define the graph/state construction
(`entcurv/graphs.py`, `entcurv/states.py`), the entropy calculation
(`entcurv/entropy.py`), the `K_v` observable (`entcurv/curvature.py`),
and the dynamics (`entcurv/dynamics.py`) — all directly readable in the
package itself, cross-referenced in [PHYSICS_MODEL.md](PHYSICS_MODEL.md).

## v1 → v2 changelog for this document

- **Closed**: curvature maps now have `scripts/plot_curvature_maps.py`
  (continuous-colorbar figure, replacing the uncommitted v1 code).
- **Closed**: size-scaling and multi-seed statistics now have
  `scripts/run_statistics_campaign.py` (also adds the Kolmogorov–Smirnov
  test and the slope-vs-N regression that weren't part of v1's figures at
  all).
- **New**: `scripts/analyze_propagation_front.py` (the threshold-fit
  analysis, Figure 3, has no v1 analogue — this whole figure is new).
- **New**: `tests/test_analytical.py` / `entcurv/canonical_states.py`
  (Section 5 is entirely new in v2).
- **New**: `ibm_validation/renyi2.py`,
  `ibm_validation/submit_renyi2_real.py`,
  `ibm_validation/local_check_renyi2.py`,
  `ibm_validation/noisy_rehearsal_renyi2.py` (Pilot 2 is entirely new in
  v2; Pilot 1's scripts are unchanged from v1).
- **Still open**: bond-dimension dependence (Table 2, Figure 5) — the one
  remaining gap from v1's original list of four.
