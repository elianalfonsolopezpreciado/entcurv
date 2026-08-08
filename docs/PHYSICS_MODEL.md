# The physics model, in detail

This is the technical companion to the code: what is actually computed,
why, and where the numerical subtleties are. It assumes you've skimmed
the paper (`paper_latex_source/paper/paper.pdf`) or at least the top-level
[README](../README.md); this document goes one level deeper, tied
directly to line numbers and function names in `entcurv/`.

## 1. The network and the state

One qubit lives on every node of a connected graph `G = (V, E)`
(`entcurv/graphs.py`). The global Hilbert space has dimension `2**N` for
`N = |V|` nodes, represented as a single dense `numpy.complex128` array
of length `2**N` (`entcurv.linalg.zero_state`).

Entanglement is induced *only* by applying gates along the graph's edges
(`NetworkState.entangle_along_edges`, `entcurv/states.py`): for each edge
`(u, v)`, a Haar-random `U(4)` unitary is applied to qubits `u` and `v`.
This is the load-bearing design choice of the whole model: two qubits can
only become entangled through a path of edges connecting them, so the
graph's topology *is* the entanglement structure, not just a label on
top of an otherwise arbitrary state. See `entcurv.linalg.apply_gate` for
how a `k`-qubit unitary is applied to arbitrary target qubits of an
`n`-qubit statevector: it transposes `psi` (reshaped as a rank-`n` tensor
of 2-dimensional axes) so the target axes come first, reshapes to a
`(2**k, 2**(n-k))` matrix, left-multiplies by `u`, then transposes back.

### Haar-random unitaries

`entcurv.linalg.haar_random_unitary(dim, rng)` generates a Haar-distributed
element of `U(dim)` via QR decomposition of a complex Ginibre random
matrix, with the diagonal-phase correction from Mezzadri (2007) (cited in
the paper) — without that correction, QR decomposition produces a
distribution that is *not* Haar-uniform (it's biased toward matrices
"close to" the identity in a specific sense related to the sign
convention of the QR decomposition itself).

## 2. Entropy

For any subset of qubits `A`, the reduced density matrix is obtained by
exact partial trace of the pure global state:
`entcurv.linalg.reduced_density_matrix(psi, n, subset_indices)`. This
reshapes `psi` so the traced-out qubits are trailing axes, reshapes to a
`(2**k, 2**(n-k))` matrix `m`, and returns `m @ m.conj().T` — the standard
"reshape and matrix-multiply" trick for a partial trace of a pure state,
exact to floating-point precision.

Von Neumann entropy (`entcurv.entropy.von_neumann_entropy`) diagonalizes
that reduced density matrix with `numpy.linalg.eigvalsh` (exploiting
Hermiticity for both speed and numerical stability over a general
eigenvalue solver), discards eigenvalues below `1e-12` (avoiding `0 *
log(0)` artifacts from floating-point noise around zero), and returns
`-sum(lambda_i * log2(lambda_i))`.

## 3. The curvature observable `K_v`

Defined in `entcurv/curvature.py`:

```
K_v(r) = S(B_v(r+1)) - 2 * S(B_v(r)) + S(B_v(r-1))
```

where `B_v(r)` is the graph-distance ball of radius `r` around node `v`
(`entcurv.curvature.ball`, via
`networkx.single_source_shortest_path_length`). This is a discrete
second difference — the same finite-difference structure as
`f''(r) ≈ f(r+1) - 2f(r) + f(r-1)` — applied to the *ball entropy
profile* `S(B_v(0)), S(B_v(1)), S(B_v(2)), ...`
(`entcurv.curvature.ball_entropy_profile`).

**Why "curvature"**: this is a *definition*, motivated by analogy (see
the paper, Section 3, for the two analogies used: Bishop–Gromov
volume-comparison curvature, and Ollivier–Forman discrete Ricci
curvature). Nothing in this codebase or the paper derives `K_v` from
first principles to equal a physical curvature. `curvature_map`
(`entcurv.curvature.curvature_map`) computes `K_v` at every node whose
ball fits within `MAX_SUBSYSTEM_QUBITS`, silently omitting (never
approximating) nodes that don't fit.

## 4. The quench and why it has zero immediate effect

`entcurv.dynamics.local_quench(state, node, rng)` applies **one**
Haar-random single-qubit unitary to the qubit at `node`
(`NetworkState.random_local_rotation`). This is the entire perturbation.

The key physical fact this codebase is built around: **unitary
conjugation preserves the eigenvalue spectrum**. A unitary applied
entirely within a region `A` cannot change the eigenvalues of `rho_A`,
and therefore cannot change `S(A)` for any region `A` that fully contains
the perturbed qubit and doesn't need to "see across" it to any other
region (which is every region, for a single-qubit unitary — `rho_A` for
any `A` containing the qubit transforms as `rho_A -> u rho_A u^dagger`
where `u` acts within `A`, which is spectrum-preserving; for `A` not
containing the qubit, `rho_A` isn't touched at all). Consequently
`K_v^quenched(t=0) == K_v^control(t=0)` to floating-point precision for
every node, including the quenched node itself. `tests/test_dynamics.py`
(`test_propagation_experiment_step_zero_has_no_curvature_difference`)
pins this down as a hard assertion, not just a claim.

This is *not* a limitation to be worked around — it is the mechanism the
whole experiment measures: the perturbation only becomes visible in `K_v`
once subsequent *entangling* gates spread it into the surrounding region.
"Does `K_v` correctly inherit locality from the underlying unitary
dynamics" is exactly the empirical question Section 4–5 of the paper
answers.

## 5. Causal (matching-based) evolution

A naive "apply a gate to every edge, in whatever order `graph.edges()`
returns them" does **not** produce a well-defined notion of "one step of
causal evolution." If two edges processed consecutively within one
nominal "layer" share a qubit, a perturbation can cross two graph hops
within what's supposed to be a single time step — silently breaking any
attempt to read a propagation velocity off of "distance vs. step" data.
(This was found and fixed during development; see the paper's Discussion
section for how it was diagnosed.)

The fix (`entcurv.dynamics.edge_matchings`): partition the graph's edges
into *matchings* — vertex-disjoint edge sets — via greedy coloring of the
graph's **line graph** (`networkx.algorithms.coloring.greedy_color` on
`networkx.line_graph(graph)`). Gates within one matching act on disjoint
qubits, so they commute and can be applied in any order within a "layer"
without changing the result — which is exactly what "simultaneous, one
graph hop of causal influence" needs to mean for the resulting
"steps vs. distance" data to be physically meaningful, in the spirit of
a Lieb–Robinson-bound-respecting discretization.
`entcurv.dynamics.propagation_experiment` cycles through the resulting
color classes round-robin, one per evolution step.

## 6. The paired control/quenched measurement

`entcurv.dynamics.propagation_experiment` is the top-level orchestrator
(see [ARCHITECTURE.md](ARCHITECTURE.md) for the full call sequence). The
key design point: **both trajectories are driven by the identical
realization of the random circuit** — two `numpy.random.Generator`
instances seeded from the same `evolve_seed`, so `brickwork_layer` draws
the exact same sequence of Haar-random matrices for `control` and
`quenched`. This isolates the causal effect of the single-qubit quench
from the (nontrivial, and nonzero even without any quench) curvature
dynamics the entangling circuit induces on its own. Comparing against a
"do nothing" static control would conflate these two effects; comparing
against an identically-seeded evolving control does not.

## 7. Reproducibility guarantee

Every result in `entcurv/`, `scripts/`, and `tests/` is deterministic
given an integer seed: `propagation_experiment(..., seed=N)` always
produces bit-identical output for the same `N`, because every source of
randomness in the call graph (`init_seed`, `quench_seed`, `evolve_seed`,
and every `haar_random_unitary` draw derived from them) is a pure
function of `N` via `numpy.random.default_rng(N).integers(...)`.
`tests/test_dynamics.py`
(`test_propagation_experiment_reproducible_with_same_seed`) checks this
directly. This guarantee does **not** extend to `ibm_validation`'s
real-hardware submission step — see
[IBM_QUANTUM_VALIDATION.md](IBM_QUANTUM_VALIDATION.md) for why a real
device cannot be bit-reproduced even with an identical seed and circuit.
