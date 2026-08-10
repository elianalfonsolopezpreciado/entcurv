# The two-copy Renyi-2 purity protocol (v2 hardware upgrade)

v1's real-hardware pilot measured `<Z_v>`, a single-qubit observable, as
a proxy for the perturbation-response signal, explicitly *not* an
entropy (see [IBM_QUANTUM_VALIDATION.md](IBM_QUANTUM_VALIDATION.md)).
v2 replaces this with a genuine entropy-based measurement: Tr(rho_A^2),
the purity of a small region A, from which the Renyi-2 entropy
`S_2(A) = -log2(Tr(rho_A^2))` follows directly. Unlike von Neumann
entropy `S(A)` (what `K_v`, Definition 1, is built from), `S_2(A)` is a
different Renyi index -- a genuine entropy of the *same qualitative
kind*, monotonically related to `S(A)` in typical cases, but not
numerically identical to it. This document derives the protocol and
records the verification that was done before it was trusted on real
hardware.

## The protocol

Given two independent copies of a state, prepared identically on
disjoint qubit registers ("copy 1" and "copy 2"), for each qubit `i` in
a chosen region `A`: apply `CNOT(copy1_i -> copy2_i)`, then `H(copy1_i)`,
then measure both qubits of that pair in the computational basis. Repeat
for every `i` in `A` (the pairs are independent of each other -- order
doesn't matter, and none of this touches qubits outside `A`). Collecting
outcome bits `(x_i)` from copy 1 and `(y_i)` from copy 2 over many shots:

```
Tr(rho_A^2) = E[ (-1)^{sum_i x_i * y_i} ]
```

This is the *destructive* variant (no ancilla, no controlled-SWAP) of the
original SWAP test, due to Ekert, Alves, Oi, Horodecki, Horodecki, Kwek
& Zurek, "Direct Estimation of Linear and Nonlinear Functionals of a
Quantum State," *Phys. Rev. Lett.* **88**, 217901 (2002). The same
two-copies-plus-beamsplitter-measurement idea was used experimentally to
measure the Renyi-2 entropy of a subregion of a larger cold-atom system
by Islam, Ma, Preiss, Tai, Lukin & Greiner, "Measuring entanglement
entropy in a quantum many-body system," *Nature* **528**, 77 (2015) --
i.e. this is an established, previously experimentally validated
technique for exactly our use case (a subregion of a larger entangled
system), not a novel or speculative protocol.

**Why untouched qubits outside A don't need to be measured or even
addressed further.** Write `rho_1 = rho_2 = rho` for the (identical)
full state of each copy. The two-copy protocol above computes
`Tr[SWAP_A (rho_1 tensor rho_2)]`, where `SWAP_A` swaps only the
`A`-labeled qubits between the two copies and acts as identity elsewhere.
A standard identity for the partial-swap trace gives
`Tr[SWAP_A (rho_1 tensor rho_2)] = Tr[rho_{A,1} rho_{A,2}]` where
`rho_{A,i} = Tr_{\bar A}(rho_i)` is the reduced state of copy `i` on `A`
alone. Since `rho_{A,1} = rho_{A,2} = rho_A` (both copies are the same
state), this equals `Tr[rho_A^2]` exactly -- the purity of the *reduced*
state on `A`, with no need to prepare, touch, or measure the complement
of `A` in either copy beyond what the shared state-preparation circuit
already does.

## Qubit cost

Measuring a `k`-qubit region this way requires **two full copies of the
whole `N`-qubit state**, i.e. `2N` qubits total (not `2k` -- both copies
must be prepared with the complete entangling circuit for the reduced
state on `A` to mean anything), plus `k` SWAP-test gate pairs touching
only the `A` qubits of each copy. For the paper's 5-node ring pilot, this
is `2 x 5 = 10` qubits total, well within any IBM Quantum backend's
qubit count.

## Verification before touching real hardware (same discipline as v1)

Before trusting the formula above, or the code in `ibm_validation/renyi2.py`
implementing it, it was checked against **exactly computable** purities on
a noiseless simulator:

1. **A maximally mixed single qubit** (half of a Bell pair, the other
   half traced out): exact `Tr(rho^2) = 0.5`; the two-copy protocol at
   300,000 shots gave `0.4974` — matches within shot noise.
2. **A 2-qubit reduced state of a 4-qubit GHZ state** (tracing out 2 of
   4 qubits): exact `Tr(rho_A^2) = 0.5` (computed via Qiskit's
   `partial_trace` independently of `entcurv`); the two-copy protocol at
   300,000 shots gave `0.5020` — matches within shot noise.
3. **The actual trajectory circuits** (5-node ring, `seed=42`, the same
   `TrajectoryPlan` used throughout the paper): at 200,000 shots per
   circuit, the maximum deviation between the two-copy estimator and
   `entcurv`'s own exact `Tr(rho_A^2)` (via `reduced_density_matrix` and
   `sum(eigvals**2)`) across all 8 (step, trajectory) combinations was
   `0.0036` — again consistent with shot noise, not a systematic bias.

Only after all three checks passed was this protocol used for a real
job. See `ibm_validation/renyi2.py` for the implementation
(`build_two_copy_purity_circuit`, `purity_from_counts`,
`ideal_purity`) and [IBM_QUANTUM_VALIDATION.md](IBM_QUANTUM_VALIDATION.md)
for how it fits into the overall pre-hardware verification pipeline.

## What this still doesn't measure

`S_2` (Renyi-2) is not `S` (von Neumann, Renyi-1) — `K_v` as defined in
the paper is built from von Neumann entropy specifically. An analogous
`K_v^{(2)}(r) = S_2(B_v(r{+}1)) - 2S_2(B_v(r)) + S_2(B_v(r{-}1))` is a
legitimate, differently-indexed cousin of `K_v`, not `K_v` itself. This
is a smaller, more defensible gap than v1's `<Z_v>` proxy (which wasn't
an entropy of any kind), but it is still a gap, and the paper says so
explicitly.

## The single-seed pilot didn't generalize cleanly — and we checked, honestly

The first real-hardware run of this protocol (seed 39, chosen for having
a large ideal signal) gave a strikingly clean result: exact transition
timing and a consistent-looking ≈0.44× magnitude compression. That
result is real, but a single seed cannot tell you whether it's
*typical*. We tested this directly with a **pre-registered** 20-seed
replication (`ibm_validation/submit_renyi2_multiseed.py`):

- **Acceptance rule, fixed before touching hardware**: seed range
  0–199, ring(5), same construction as the single-seed pilot; accept a
  seed if `max(|ideal delta purity(t=2)|, |ideal delta purity(t=3)|) > 0.10`
  (a threshold set above the ~0.08–0.09 noise floor established by the
  `fake_fez` rehearsal). Applied mechanically to seeds 0–199, this
  accepts exactly 20 seeds — `PREREGISTERED_SEEDS` in the module, which
  `verify_preregistration()` recomputes from the rule itself so the list
  is never hand-edited out of sync with the stated criterion.
- All 160 circuits (20 seeds × 8 circuits each) were batched into one
  job, submitted to `ibm_marrakesh` (job `d9siudvpemts73ctpk6g`,
  2026-08-09), and completed in **90 seconds of QPU time**.

**The honest result: real, but much more modest than one seed
suggested.**

| Statistic | Single seed (39) | 20-seed replication |
|---|---|---|
| Peak-timing match | exact (1/1) | 11/20 (55%) — well above the 25% chance rate, far from "always" |
| Compression factor | 0.44× (one point) | mean 0.52, **std. 0.31** (range 0–1.08) |
| Correlation (signal steps `t=2,3`) | not computed (n=4, too few) | `r=0.41`, `p=0.008`, `n=40` — real, significant, moderate |
| Correlation (all steps pooled) | — | `r=0.67`, `p≈8e-12` — inflated by trivial near-zero agreement at `t=0,1` |

The pooled `r=0.67` looks dramatic but is doing less work than it
appears: at `t=0,1` the ideal value is *exactly* zero (the
zero-immediate-effect invariant) and the hardware value is small by
construction, so both sit near the origin regardless of whether the
protocol tracks anything real. The harder, fairer test — `t=2,3` only,
where the signal actually lives — gives `r=0.41`: real evidence of a
genuine relationship, not the near-perfect picture the single seed gave.

**Why we report this as an improvement, not a setback.** Before this
replication, Pilot 2's evidence was explicitly flagged as "too small a
sample to report a correlation" (`n=4`). Now there is an actual
effect-size estimate (`n=40`), obtained from a rule fixed *before*
seeing any real-hardware data — the textbook way to avoid fooling
yourself with a favorable-looking single case. That the effect turned
out to be real-but-moderate rather than clean-and-strong is exactly the
kind of finding pre-registration exists to surface honestly.

Verified in the same way as the single-seed pilot before touching
hardware: `verify_preregistration()` recomputes the accepted-seed list
purely classically (no network access), and the underlying two-copy
protocol was already validated against exact simulation (see above)
before this replication reused it unchanged.
