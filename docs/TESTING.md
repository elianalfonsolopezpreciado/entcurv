# Testing

```bash
pytest tests/ -v
```

32 tests (21 in v1, plus 7 analytical-calibration and 4 critical-chain
calibration tests added in v2), all under ~25 seconds, zero network
access, zero randomness left unseeded. This document lists what each one
checks and, more importantly, *why* — several of these tests exist
specifically because an earlier, subtly wrong implementation passed
everything except them.

## `tests/test_graphs.py` (6 tests)

Sanity checks on the graph generators in `entcurv/graphs.py`:
`test_ring`, `test_square_lattice`, `test_binary_tree`,
`test_erdos_renyi_connected`, `test_random_regular_connected_degree`,
`test_node_labels_are_consecutive_ints`. These confirm node counts,
connectivity, degree sequences, and — importantly for every downstream
module — that node labels are always consecutive integers `0..N-1`
across every generator (`states.py`, `curvature.py`, and
`ibm_validation` all assume this).

## `tests/test_entropy.py` (6 tests)

- `test_product_state_zero_entropy`: a product state (no entangling
  gates applied) has exactly zero entropy for any subset.
- `test_bell_state_entropy_is_one_bit`: a 2-qubit Bell pair has entropy
  exactly 1 bit for either qubit alone, and the two single-qubit
  entropies agree with each other (symmetric bipartition).
- `test_ghz_state_any_nontrivial_cut_is_one_bit`: a GHZ state has entropy
  exactly 1 bit across *every* nontrivial bipartition — a stronger,
  less obvious check than the Bell-pair case, and a good regression test
  for `reduced_density_matrix`'s handling of non-contiguous subsets.
- `test_mutual_information_nonnegative_and_symmetric`: `I(A:B) = I(B:A)`
  and `I(A:B) >= 0` (up to floating-point slack), both required
  properties of quantum mutual information.
- `test_reduced_density_matrix_is_trace_one_hermitian`: `Tr(rho) = 1`,
  `rho = rho^dagger`, and all eigenvalues are non-negative (up to
  floating-point slack) — the three defining properties of a valid
  density matrix, checked directly on `reduced_density_matrix`'s output
  rather than assumed.
- `test_von_neumann_entropy_handles_pure_state_rho`: a rank-1 (pure)
  density matrix gives exactly zero entropy — the boundary case where
  the `eigvals > 1e-12` floor in `von_neumann_entropy` matters most.

## `tests/test_curvature.py` (5 tests)

- `test_ball_radius_zero_is_just_the_node`,
  `test_ball_grows_with_radius_on_ring`: `ball()` returns the expected
  node sets on a known small graph.
- `test_product_state_has_zero_curvature_everywhere`: on an unentangled
  state, `K_v = 0` for every node (a flat ball-entropy profile has zero
  second difference).
- `test_local_unitary_does_not_change_curvature`: **the load-bearing test
  of the whole model.** Applies a Haar-random single-qubit unitary to one
  node of an already-entangled state and asserts `curvature_map` is
  unchanged (within `1e-8`) at *every* node, not just the perturbed one.
  This is the static (single-state) version of the dynamical invariant
  `propagation_experiment` depends on — see
  [PHYSICS_MODEL.md](PHYSICS_MODEL.md) §4 for why this must be true.
- `test_entropic_curvature_requires_positive_radius`: `entropic_curvature`
  raises `ValueError` for `r < 1` rather than silently returning a
  nonsensical value.

## `tests/test_dynamics.py` (4 tests)

- `test_norm_preserved_under_entangle_and_quench_and_evolution`: after a
  full entangle → quench → multi-step evolution sequence, `||psi|| = 1`
  to `1e-9` — a basic but essential unitarity check that would catch a
  broken gate-application implementation immediately.
- `test_propagation_experiment_step_zero_has_no_curvature_difference`:
  the dynamical version of `test_local_unitary_does_not_change_curvature`
  — at `step=0` (immediately after the quench, before any evolution),
  `delta_K = 0` for every recorded node. This is the specific assertion
  that would have caught the "naive edge-iteration order breaks
  locality" bug described in [PHYSICS_MODEL.md](PHYSICS_MODEL.md) §5, had
  it manifested at step 0 (it doesn't — that bug affects later steps —
  which is precisely why the *next* test matters too).
- `test_propagation_experiment_produces_finite_records`: no `NaN`/`inf`
  in `delta_K`, and every `distance` is a non-negative finite number —
  catches silent numerical blow-ups.
- `test_propagation_experiment_reproducible_with_same_seed`: running
  `propagation_experiment` twice with the same `seed` produces
  bit-identical `delta_K` values (`1e-12` tolerance) at every matching
  `(step, node)` pair. This is what backs the reproducibility claim in
  [PHYSICS_MODEL.md](PHYSICS_MODEL.md) §7 and the paper's "Reproducibility"
  section — it isn't just asserted in prose, it's a CI-checkable
  property.

## `tests/test_analytical.py` (7 tests, added in v2)

Calibrates `entcurv` against four canonical states with *independently
derived* closed-form predictions, built via `entcurv/canonical_states.py`
— see [ANALYTICAL_RESULTS.md](ANALYTICAL_RESULTS.md) for the full
derivations. These are a different kind of test from everything above:
the others check internal consistency and invariants; these check the
simulation against ground truth computed by hand.

- `test_product_state_zero_entropy_every_region`: trivial baseline,
  `S(A)=0` everywhere.
- `test_bell_pair_entropy_matches_closed_form`: `S(A)=1` iff `A` contains
  exactly one of the pair, `0` otherwise, checked across many subsets.
- `test_ghz_entropy_one_bit_every_nontrivial_subset`: `S(A)=1` for every
  proper nonempty subset of a GHZ state, `0` at the empty/full endpoints.
- `test_ghz_curvature_four_case_classification`: the exact four-value
  classification of `K_v` on a GHZ state (`0`, `-1`, `+1`, `0` depending
  on where the ball sequence crosses proper→full saturation) — the
  strongest of these checks, since it pins down `K_v`'s *value*, not just
  `S(A)`.
- `test_w_state_entropy_matches_binary_entropy_of_ball_fraction`:
  `S(A) = H(|A|/N)` (binary Shannon entropy) for a W state, depending
  only on subset size.
- `test_w_state_curvature_matches_closed_form_from_ball_sizes`: `K_v(r)`
  on a W state matches the closed form built purely from combinatorial
  ball sizes (Eq. in ANALYTICAL_RESULTS.md §4) — the richest check, since
  it's a smooth non-trivial function, not just `{0, ±1}`.
- `test_w_state_is_permutation_symmetric_regardless_of_build_order`:
  the W-state constructor gives the same physical state (same `S(A)` for
  matching subsets) regardless of the node order used to build it, as
  required by the state's permutation symmetry.

## `tests/test_critical_chain.py` (4 tests, added in v2)

Calibrates `entcurv` against the exact ground state of the critical
transverse-field Ising chain, checked against the independently-known
Calabrese-Cardy CFT entanglement-scaling formula — see
[ANALYTICAL_RESULTS.md](ANALYTICAL_RESULTS.md) §5. Unlike
`test_analytical.py`'s exact closed forms, this is an *asymptotic*
prediction with finite-size corrections, so these tests check
convergence rather than exact equality.

- `test_ground_state_is_normalized`: basic sanity check on the sparse
  exact-diagonalization ground state.
- `test_fitted_central_charge_converges_toward_exact_value`: fitting
  `S(l)` against the CFT formula's functional form recovers `c/3`
  increasingly accurately as chain length `N` grows — checks both that
  the largest-`N` fit is close to exact *and* that the error shrinks
  monotonically with `N` (the signature of a correct asymptotic
  approximation, not a coincidental match at one size).
- `test_kv_matches_cft_formula_prediction`: `K_v(r)`, computed exactly by
  `entcurv`, matches the value obtained by substituting the CFT formula
  into Definition 1, at `r >= 2` where finite-size corrections are
  smaller.
- `test_kv_is_translation_invariant_on_periodic_critical_chain`: `K_v` is
  identical (to floating-point precision) at every node of a periodic
  chain, and uniformly negative — the "constant curvature" signature
  expected of a homogeneous, boundary-free state.

## What is *not* covered by this suite

- `ibm_validation/` has its own, separate verification layer
  (`ibm_validation.local_check`, `ibm_validation.noisy_rehearsal`) rather
  than pytest tests, because it depends on Qiskit (an optional
  dependency) and, for the final stage, a live network connection to IBM
  Quantum — neither appropriate for a fast, hermetic `pytest tests/`
  run. See [IBM_QUANTUM_VALIDATION.md](IBM_QUANTUM_VALIDATION.md).
- `scripts/run_experiment.py`'s plotting code (`make_plots`) has no
  dedicated test — it's a thin, low-risk wrapper around `matplotlib`
  calls on already-tested data.
- There is no test asserting specific numeric values for any of the
  paper's reported figures/tables (e.g. the exact `K_v` range on the
  16-node ring) — those are one-off illustrative runs
  ([REPRODUCING_THE_PAPER.md](REPRODUCING_THE_PAPER.md)), not invariants
  the library guarantees to reproduce exactly across NumPy/BLAS versions
  (eigenvalue ordering and floating-point rounding can differ at the
  `1e-10`–`1e-12` level across platforms, which is why the tests above
  use `pytest.approx` with explicit tolerances rather than exact
  equality).

## Adding a new test

Follow the existing pattern: build the smallest state that isolates the
property you care about (a 2–4 qubit `NetworkState` is usually enough —
see the Bell-pair and GHZ-state constructions in `test_entropy.py` for
the idiom), assert with an explicit `abs=` tolerance via
`pytest.approx`, and prefer asserting an invariant (unitarity,
reproducibility, a known closed-form entropy value) over a specific
numeric output that depends on incidental details like RNG stream
consumption order.
