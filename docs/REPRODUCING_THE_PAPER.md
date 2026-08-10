# Reproducing the paper's figures and tables

This maps every figure/table in `paper_latex_source/paper/paper.tex` (v2)
to what actually produced it, with an exact command where one exists.
We'd rather tell you plainly where a reproduction script is *not*
currently in this repository than imply a command works when it doesn't.

**v2 update:** all four gaps identified in v1 of this document are now
closed (curvature maps, size-scaling/statistics, and — as of the second
v2 revision — bond-dimension) — see the changelog at the bottom. Every
figure and table in the paper now has a committed, one-command
reproduction script.

## Section 5: analytical calibration (new in v2, fully reproducible)

Propositions 1–4 (product state, Bell pair, GHZ state, W state):
`entcurv/canonical_states.py` builds the four states;
`tests/test_analytical.py` checks each against its closed-form
prediction.

Section 5.1, Figure 1 (critical-chain calibration against the
Calabrese-Cardy CFT formula): `entcurv/critical_chain.py` builds the
exact ground state; `tests/test_critical_chain.py` checks it.

```bash
pytest tests/test_analytical.py tests/test_critical_chain.py -v
python scripts/critical_chain_calibration.py    # regenerates Figure 1 + prints all numbers
```

Full derivations for both: [ANALYTICAL_RESULTS.md](ANALYTICAL_RESULTS.md).

## Section 6: numerical results

### Figure 2: curvature maps (16-node ring, 4x4 square lattice)

**Reproducible directly (closed in v2):**

```bash
python scripts/plot_curvature_maps.py --seed 0
```

Produces `paper_latex_source/paper/figures/curvature_maps_v2.png` and
prints the min/max/mean/std/degree-correlation numbers quoted in the
paper's Section 6.1.

### Figures 3–4: propagation front + threshold-sensitivity fit (16-node ring)

**Reproducible directly:**

```bash
python scripts/run_experiment.py --topology ring --size 16 --seed 0 --n-steps 10 --tag ring_large
python scripts/analyze_propagation_front.py --topology ring --size 16 --seed 0 --n-steps 10
```

The first command produces `results/propagation_ring_large.{csv,png}`
(Figure 3). The second produces `results/front_fit_ring16.{csv,png}`
(Figure 4) and prints the per-threshold velocity fits and the
exact-causal-bound comparison quoted in Section 6.2.

### Table 1 + Figure 5: size dependence (rings, N=8..18)

**Reproducible directly (closed in v2):**

```bash
python scripts/run_statistics_campaign.py --n-seeds 100 --size-scaling-seeds 50
```

Produces `results/size_scaling_v2_{raw,slopes}.csv`,
`results/size_scaling_v2_regression.txt` (the slope-vs-N regression:
$p$-value, $R^2$), and `results/size_scaling_v2.png`. This is a 300-run
sweep (50 seeds x 6 sizes); expect a few minutes.

### Table 2 + Figure 6: bond-dimension dependence

**Reproducible directly (closed in the second v2 revision):**

```bash
python scripts/bond_dimension_experiment.py
```

Produces `results/bond_dimension_v2.csv` and
`paper_latex_source/paper/figures/bond_dimension_v2.png` — a direct
`numpy.linalg.svd` truncation of the midpoint cut of an open 12-qubit
chain (`entcurv.graphs.path`), applied to the same matching-based
brickwork evolution used throughout this paper. This is deliberately a
small, direct SVD truncation, not a general bond-dimension-limited
*contraction engine* (extending to general graphs would need a properly
canonicalized tree tensor network or PEPS contraction — that remains out
of scope; see [ROADMAP.md](ROADMAP.md) item 2).

### Figure 7: statistics across many networks (100 seeds x 3 topologies)

**Reproducible directly (closed in v2), same command as size-scaling
above** (`run_statistics_campaign.py` produces both in one run):
produces `results/statistics_v2_{raw,summary,ks_tests}.csv` and
`results/statistics_v2_summary.png`, including the Kolmogorov–Smirnov
test $p$-values quoted in Section 6.5.

## Section 7: hardware validation (reproducible in structure, not bit-for-bit)

**Pilot 1, single-seed** (Figure 8; mean absolute error 0.050, Pearson
`r=0.945` (n=20), 7s QPU time): `ibm_validation/`, documented in
[IBM_QUANTUM_VALIDATION.md](IBM_QUANTUM_VALIDATION.md).

```bash
python -m ibm_validation.local_check
python -m ibm_validation.noisy_rehearsal
python -c "from ibm_validation.submit_real import submit; submit(confirm=True)"
python -m ibm_validation.make_paper_figure ibm_quantum_results/<your_new_csv>
```

**Pilot 1, 20-seed pre-registered replication** (Figure 9; per-seed
`r=0.969±0.024`, pooled `r=0.980` on `n=400`, 90s QPU time — the
single-seed result held up, unlike Pilot 2's, see
[IBM_QUANTUM_VALIDATION.md](IBM_QUANTUM_VALIDATION.md) §6):
`ibm_validation/submit_z_multiseed.py`.

```bash
python -c "from ibm_validation.submit_z_multiseed import verify_preregistration, PREREGISTERED_SEEDS; assert verify_preregistration() == PREREGISTERED_SEEDS"
python -c "from ibm_validation.submit_z_multiseed import submit; submit(confirm=True)"
python -m ibm_validation.make_z_multiseed_figure ibm_quantum_results/<your_new_csv>
```

**Pilot 2, single-seed** (Figure 10; correct transition timing, ~0.44x
magnitude compression, 11s QPU time, the two-copy Renyi-2 protocol —
*not* reported as a Pearson correlation, since `n=4` steps is too few for
that to be a meaningful effect-size statistic, see
[RENYI2_PROTOCOL.md](RENYI2_PROTOCOL.md)): `ibm_validation/renyi2.py`
and `ibm_validation/submit_renyi2_real.py`.

```bash
python -m ibm_validation.local_check_renyi2
python -m ibm_validation.noisy_rehearsal_renyi2
python -c "from ibm_validation.submit_renyi2_real import submit; submit(confirm=True)"
```

**Pilot 2, 20-seed pre-registered replication** (Figure 11; `r=0.41`
on signal-bearing steps, 55% peak-timing match, compression factor
`0.52±0.31` — the honest, more modest picture that replaces the
single seed's clean-looking result, see
[RENYI2_PROTOCOL.md](RENYI2_PROTOCOL.md)): `ibm_validation/submit_renyi2_multiseed.py`.

```bash
python -c "from ibm_validation.submit_renyi2_multiseed import verify_preregistration, PREREGISTERED_SEEDS; assert verify_preregistration() == PREREGISTERED_SEEDS"
python -c "from ibm_validation.submit_renyi2_multiseed import submit; submit(confirm=True)"
```

Stages before the final real-hardware submission are free and reproduce
exactly for all four real-hardware jobs; **the real-hardware submission
step cannot be bit-reproduced for any of them** — a real device's
calibration drifts between runs, so a fresh submission with the
identical seeds and circuits will land on a different (though, if the
device and pipeline are both healthy, qualitatively similar) result. The
specific numbers in the paper are tied to job `d9roetfpemts73cssj00` on
`ibm_marrakesh` (Pilot 1 single-seed, 2026-08-08), job
`d9stjkopdb6s73e6f9d0` on `ibm_marrakesh` (Pilot 1 20-seed replication,
2026-08-10), job `d9s0ed9dsedc73ah73g0` on `ibm_fez` (Pilot 2
single-seed, 2026-08-08), and job `d9siudvpemts73ctpk6g` on
`ibm_marrakesh` (Pilot 2 20-seed replication, 2026-08-09), and are not
expected to reproduce exactly on a rerun.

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
- **Closed**: bond-dimension dependence now has
  `scripts/bond_dimension_experiment.py` (a direct SVD truncation,
  closing the last of v1's four documented gaps).
- **New**: `scripts/analyze_propagation_front.py` (the threshold-fit
  analysis has no v1 analogue — this whole figure is new).
- **New**: `tests/test_analytical.py` / `entcurv/canonical_states.py`
  and `tests/test_critical_chain.py` / `entcurv/critical_chain.py`
  (analytical calibration, Section 5, is entirely new in v2).
- **New**: `ibm_validation/renyi2.py`,
  `ibm_validation/submit_renyi2_real.py`,
  `ibm_validation/local_check_renyi2.py`,
  `ibm_validation/noisy_rehearsal_renyi2.py` (Pilot 2 is entirely new in
  v2; Pilot 1's scripts are unchanged from v1).
- **All four of v1's originally-documented gaps are now closed.** Every
  figure and table in the paper has a committed, one-command
  reproduction script as of this revision.
