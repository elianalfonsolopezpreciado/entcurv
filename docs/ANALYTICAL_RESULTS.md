# Analytical results: calibrating K_v against known entanglement structure

Everything in the original paper (v1) was numerical: $K_v$ was computed
on Haar-random entangling circuits and reported empirically, but never
checked against a state where the entanglement structure — and hence the
"correct" answer — was known independently and in closed form. This
document derives four such checks and states exactly what
`entcurv/canonical_states.py` and `tests/test_analytical.py` verify
against them, each to floating-point precision.

Notation: $N$ = number of nodes/qubits, $B_v(r)$ = graph-distance ball of
radius $r$ around $v$, $k(r) = |B_v(r)|$ (a purely combinatorial,
graph-dependent quantity), $S(A)$ = von Neumann entropy of region $A$,
$K_v(r) = S(B_v(r{+}1)) - 2S(B_v(r)) + S(B_v(r{-}1))$ (Definition 1 of
the paper).

## 1. Product state — the trivial baseline

**Claim.** $|\psi\rangle = |0\rangle^{\otimes N} \Rightarrow S(A) = 0$ for
every region $A$, hence $K_v(r) = 0$ for every $v, r$.

**Proof.** A product state's reduced density matrix on any subset is a
pure state ($\rho_A = |0\rangle_A\langle 0|_A$), and a pure state has a
single eigenvalue $1$, giving $S(A) = -1\log_2 1 = 0$. $\blacksquare$

Trivial, but establishes the floor: `curvature_map` must return exactly
$0$ everywhere on an unentangled state, and does (already checked in v1
by `tests/test_curvature.py::test_product_state_has_zero_curvature_everywhere`;
reconfirmed here via the explicit `product_state` constructor).

## 2. Bell pair — locality of $K_v$

**Setup.** A single Bell pair on nodes $(u, w)$, every other qubit left
in $|0\rangle$: $|\psi\rangle =
\tfrac{1}{\sqrt2}(|0\rangle_u|0\rangle_w + |1\rangle_u|1\rangle_w)
\otimes |0\rangle^{\otimes(N-2)}$.

**Claim.** $S(A) = 1$ (bit) if $A$ contains exactly one of $\{u, w\}$;
$S(A) = 0$ otherwise (both or neither in $A$).

**Proof.** If $A$ contains neither $u$ nor $w$, or both, $\rho_A$ is a
product of the (pure) untouched qubits with either the full Bell pair
(pure) or nothing — pure either way, $S=0$. If $A$ contains exactly one
of $\{u,w\}$, tracing out its partner leaves the maximally mixed
single-qubit state $\rho = \tfrac12 I$ (the reduced state of either half
of a Bell pair), tensored with the pure untouched qubits — entropy
exactly $1$ bit, contributed entirely by that one qubit. $\blacksquare$

**Consequence for $K_v$.** Define $f(r) = \mathbb{1}[B_v(r)$ contains
exactly one of $\{u,w\}]$. Since balls grow monotonically with $r$, and
writing $d_1 = \min(d(v,u), d(v,w))$, $d_2 = \max(d(v,u), d(v,w))$: $f$ is
a boxcar, $f(r)=1$ for $d_1 \le r < d_2$ and $0$ otherwise (identically
zero if $d_1 = d_2$, i.e. $v$ equidistant from both). $K_v(r)$ is the
discrete second difference of this boxcar, and is therefore supported
**only** within one step of $r=d_1$ or $r=d_2$ — i.e. $K_v$ correctly
localizes to the graph-distance shells where the ball's membership
*changes* with respect to the pair, and is exactly zero everywhere else,
including at nodes arbitrarily entangled-adjacent-looking but far in
graph distance. This is a clean, checkable statement of locality that
does not depend on any dynamics or randomness — it's a static property of
$K_v$ itself. `tests/test_analytical.py::test_bell_pair_entropy_matches_closed_form`
checks the $S(A)$ formula directly (stronger than checking $K_v$ alone,
since $K_v$ is derived from it); the ad hoc verification during
development additionally confirmed zero unexpected-nonzero $K_v$ values
away from $\{d_1, d_2\}$ across all nodes of a 12-node ring.

## 3. GHZ state — a four-case exact classification

**Setup.** $|\psi\rangle = \tfrac{1}{\sqrt2}(|0\rangle^{\otimes N} +
|1\rangle^{\otimes N})$, built via one Hadamard plus a cascade of CNOTs
along a BFS spanning tree of the graph (`ghz_state`) — any spanning tree
gives the identical final state, since the result depends only on which
$N$ qubits end up correlated, not the preparation order.

**Claim.** $S(A) = 1$ for every *nontrivial proper* subset ($0 < |A| <
N$); $S(A) = 0$ for $A = \emptyset$ or $A = V$.

**Proof.** $\rho_A = \tfrac12\left(|0\rangle_A\langle 0|_A +
|1\rangle_A\langle 1|_A\right)$ for any proper nonempty $A$ — a
rank-2 matrix with eigenvalues $\{\tfrac12,\tfrac12\}$, entropy exactly
$1$ bit, independent of $|A|$ or which nodes. For $A=\emptyset$ or
$A=V$, $\rho_A$ is pure, entropy $0$. $\blacksquare$

**Consequence for $K_v$ — the four cases.** Because $S$ only takes the
values $\{0, 1\}$ and balls grow monotonically, classify each ball
$B_v(r)$ as "proper" ($0<|B_v(r)|<N$, $S=1$) or "full" ($|B_v(r)|=N$,
$S=0$); once a ball is full, every larger ball is too. For the triple
$(B_v(r{-}1), B_v(r), B_v(r{+}1))$, only four orderings are possible, and
each gives an exact $K_v$:

| $(r{-}1, r, r{+}1)$ | $S$ values | $K_v(r)$ |
|---|---|---|
| (proper, proper, proper) | (1,1,1) | $0$ |
| (proper, proper, full) | (1,1,0) | $-1$ |
| (proper, full, full) | (1,0,0) | $+1$ |
| (full, full, full) | (0,0,0) | $0$ |

("full, proper, ..." is impossible — monotonicity forbids a full ball
becoming proper again at larger $r$.) In words: **$K_v$ is exactly zero
everywhere on a GHZ state except at the graph-distance shell where a
node's ball first saturates the whole graph**, where it takes the value
$-1$ one step before full saturation-completion and $+1$ one step after.
This gives a first-principles derivation of the "boundary effect"
already reported empirically in the v1 paper's curvature-map figures
(nodes near a lattice boundary showing $K_v$ closer to zero — consistent
with never reaching the "proper $\to$ full" transition inside the finite
ball-radius cap, versus interior nodes on a small enough graph that do
cross it) — the same qualitative effect, now with an exact mechanism
behind it for at least one canonical state family.
`tests/test_analytical.py::test_ghz_curvature_four_case_classification`
checks all four cases exactly, at multiple nodes and radii, on two
different topologies.

## 4. W state — a smooth, non-trivial closed form

**Setup.** $|\psi\rangle = \tfrac{1}{\sqrt N}\sum_{i=1}^N
|0\cdots1_i\cdots0\rangle$ (exactly one excitation, equal superposition
over which qubit holds it), built via a cascade of $N{-}1$ real
"beamsplitter" rotations (`w_state` — see the derivation in its
docstring; verified inductively and numerically).

**Claim.** For any subset $A$ with $|A|=k$, $S(A) = H(k/N)$, the binary
Shannon entropy of $k/N$ — **depending only on $|A|$**, not on which
specific $k$ nodes.

**Proof sketch (standard result; see Dür, Vidal & Cirac, *Phys. Rev. A*
**62**, 062314 (2000), for the $N=3$ case and the general pattern).**
Tracing out the $N-k$ qubits not in $A$: with probability $(N-k)/N$ the
excitation was among the traced-out qubits, leaving $A$ in
$|0\rangle_A^{\otimes k}$; with probability $k/N$ the excitation was in
$A$, leaving $A$ in the (renormalized) $k$-qubit W state. These two
branches correspond to orthogonal states of the traced-out complement (an
excitation at a specific traced-out qubit is orthogonal to no
excitation there), so $\rho_A$ is *exactly* diagonal in this
two-outcome basis, with no cross terms surviving the partial trace:
$\rho_A = \tfrac{N-k}{N}|0\rangle_A\langle 0|_A + \tfrac{k}{N}|W_k\rangle_A\langle W_k|_A$.
Both projectors are rank 1 and orthogonal, so
$S(A) = H\!\left(\tfrac{k}{N}\right)$. $\blacksquare$

**Consequence for $K_v$.** Substituting directly into Definition 1:

$$K_v(r) = H\!\left(\frac{k(r{+}1)}{N}\right) - 2H\!\left(\frac{k(r)}{N}\right) + H\!\left(\frac{k(r{-}1)}{N}\right)$$

where $k(r) = |B_v(r)|$ is a **purely combinatorial, graph-topology
quantity** — entirely decoupled from any quantum randomness. This is the
richest of the four checks: unlike the product/GHZ cases (which only
ever produce $0$, $\pm1$), the W-state prediction is a smooth,
non-trivial function of the ball-size sequence alone, computable exactly
from the graph structure with no reference to the quantum state at all
once the formula is derived — and `entcurv`'s full statevector simulation
(state preparation, partial trace, diagonalization, second difference)
must reproduce it to match. It does, to $\lesssim 10^{-7}$ (limited only
by `pytest.approx`'s tolerance, not by any approximation in the code) —
see `test_w_state_curvature_matches_closed_form_from_ball_sizes`, checked
on both a ring and a binary tree.

## What this does and doesn't establish

These four checks confirm that `entcurv`'s entropy/curvature pipeline
computes $K_v$ *correctly* — i.e., matches independently-derived ground
truth — on states with known entanglement structure. They do **not**
constitute the stronger calibration a reviewer might reasonably still
want: comparing $K_v$ against a state where the *bulk geometry* is known
independently (e.g. a HaPPY code on a hyperbolic tiling, where the bulk
curvature is negative and constant by construction) remains future work
— see [ROADMAP.md](ROADMAP.md). Product/Bell/GHZ/W states have simple,
exactly-solvable entanglement structure, but none of them is a model of
a curved bulk geometry in the AdS/CFT sense; they calibrate the
*machinery*, not the *geometric interpretation*.
