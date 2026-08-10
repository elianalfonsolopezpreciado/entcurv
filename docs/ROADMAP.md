# Roadmap / where to contribute

Honest, prioritized list of what would most improve this project, from
smallest-effort to largest. None of this is promised or in progress
unless noted — it's a map of the gaps, for anyone (including future us)
picking this up.

## Near-term, small effort

1. ~~Commit the missing figure-reproduction scripts.~~ **Done in v2**, all
   four of the originally-documented gaps: curvature maps
   (`scripts/plot_curvature_maps.py`), size-scaling and multi-seed
   statistics (`scripts/run_statistics_campaign.py`), and bond-dimension
   truncation (`scripts/bond_dimension_experiment.py`, a direct
   `numpy.linalg.svd` truncation — see item 2 for the bigger, still-open
   ask this does *not* attempt). See
   [REPRODUCING_THE_PAPER.md](REPRODUCING_THE_PAPER.md).
2. **A general bond-dimension-limited contraction *engine*** for
   arbitrary graphs (not just 1D chains). `scripts/bond_dimension_experiment.py`
   (item 1) already does the simple 1D-chain SVD truncation the paper's
   Table 2 needs; what remains open is the harder engineering problem —
   a properly canonicalized tree tensor network or PEPS contraction for
   general graph topologies, slotting in behind `entropy_of_subset`'s
   interface (see [ARCHITECTURE.md](ARCHITECTURE.md), "Extension
   points").
3. **CI**: a GitHub Actions workflow running `pytest tests/ -v` on push
   would catch regressions automatically; there is none yet.

## Medium-term

4. **A real bond-dimension-limited backend for general graphs** (not just
   1D chains): a properly canonicalized tree tensor network or PEPS
   contraction, letting `entcurv` scale past the `2**N` /
   `MAX_SUBSYSTEM_QUBITS=13` exact-diagonalization ceiling at the cost of
   introducing (and needing to separately validate) approximation error.
   This was explicitly scoped out of the original project for being a
   substantially larger and more error-prone engineering effort than a
   first study warranted — see the paper's Section 4.5. `quimb` or
   `tensornetwork` are the natural libraries to build this on rather than
   writing tensor contraction from scratch.
5. **GPU-accelerated exact backend.** The `2**N` statevector and
   `2**k x 2**k` reduced-density-matrix diagonalization in
   `entcurv/linalg.py` are both embarrassingly parallelizable operations
   that libraries like CuPy, PyTorch, or JAX can offload to a GPU with
   comparatively little code change (the interface — apply a unitary to a
   dense statevector, diagonalize a Hermitian matrix — doesn't change,
   only the array backend does). This would raise
   `MAX_NETWORK_QUBITS`/`MAX_SUBSYSTEM_QUBITS` without changing the
   physics or the exactness guarantee, unlike item 4. Not attempted here:
   this repository was developed on CPU-only hardware with no GPU
   available to write or benchmark such a backend against.
6. **Shot-efficient hardware tomography toward `K_v` itself.** **Partially
   done in v2**: `ibm_validation/renyi2.py` measures a genuine entropy
   (Renyi-2, via a two-copy destructive-SWAP-test protocol) on real
   hardware, closing part of the gap the `delta_Z_v` proxy left open —
   see [RENYI2_PROTOCOL.md](RENYI2_PROTOCOL.md). What remains: `K_v` is
   built from *von Neumann* entropy specifically, a different Renyi index
   from what the two-copy protocol measures. Closing that last gap most
   plausibly needs either classical shadows (Huang, Kueng, Preskill 2020),
   which reconstruct many observables from a shared pool of randomized
   measurements instead of one setting per observable, or a larger (paid)
   IBM Quantum plan affording enough shots for a shadow-based von Neumann
   entropy estimator. See
   [IBM_QUANTUM_VALIDATION.md](IBM_QUANTUM_VALIDATION.md) §6.

## Larger, more speculative

7. **A HaPPY-code test against known *curved* bulk geometry.**
   **Partially done in v2**: `entcurv/critical_chain.py` calibrates $K_v$
   against the exact ground state of a critical Ising chain, matching
   the independently-known Calabrese-Cardy CFT entanglement-scaling
   formula — see [ANALYTICAL_RESULTS.md](ANALYTICAL_RESULTS.md) §5. What
   remains: a critical chain's holographic dual is uniform ($AdS_2$-like),
   not genuinely *curved*. A stronger test needs a HaPPY code
   (Pastawski, Yoshida, Harlow & Preskill 2015) on a hyperbolic $\{5,4\}$
   or $\{5,3\}$ tiling, where bulk curvature is negative *and spatially
   varying* by construction — a substantially larger implementation
   (correctly wiring a perfect-tensor pentagon code's bulk/boundary legs
   onto a hyperbolic tessellation graph) that was judged too large a new
   source of potential subtle bugs to attempt alongside everything else
   in this revision, and is left as the natural next step for whoever
   picks this up.
8. **A systematic hardware noise-vs-depth study**: more topologies, more
   evolution steps, more system sizes, on real IBM Quantum hardware, to
   test the falsifiable prediction stated in the paper's Discussion
   section ("hardware/ideal correlation should degrade with depth, not
   stay flat or collapse to zero"). **Partially done**: both pilots now
   have a pre-registered multi-seed replication.
   Pilot 2's (Section 7.8 of the paper, `ibm_validation/submit_renyi2_multiseed.py`)
   gave it an actual effect-size estimate for the first time (`r=0.41`,
   `p=0.008`, `n=40` on the signal-bearing steps) — real but moderate,
   with substantial seed-to-seed variability (peak-timing match only
   55%; compression factor `0.52±0.31`). Pilot 1's (Section 7.6,
   `ibm_validation/submit_z_multiseed.py`) held up far more tightly:
   per-seed `r=0.969±0.024` across all 20 seeds, none below `r=0.88`.
   What remains: extending either pilot to more topologies and system
   sizes, which requires either a paid QPU-time plan or patience across
   many monthly 10-minute allowances.
9. **An analogous entropic-curvature-style metric for classical sequence
   models** (spiking neural networks, hyperdimensional computing): if a
   `K_v`-like second-difference-of-an-information-quantity construction
   is meaningful for entanglement entropy on a graph-supported quantum
   state, an open question is whether an analogous construction (e.g. a
   discrete second difference of some information-flow quantity over a
   network's layers/timesteps) is meaningful for classical models that
   process sequential information. This is explicitly speculative — a
   research question to investigate, not a result to expect — and would
   be a substantial, separate piece of work from everything else in this
   repository, likely warranting its own package rather than an
   extension of `entcurv`.

## Explicitly out of scope for this repository

- **A custom OS/unikernel for running these computations.** The
  `MAX_NETWORK_QUBITS=18` / `MAX_SUBSYSTEM_QUBITS=13` ceiling is set by
  the `O(2^N)` / `O(2^{3k})` cost of exact statevector simulation and
  dense Hermitian diagonalization — compute- and memory-bound, not
  OS-scheduler-bound. A unikernel would not move this ceiling; a GPU
  backend (item 5) or a bond-dimension-limited backend (item 4) would.
  If you're looking for a systems-programming project, either of those
  is the one that actually addresses the model's real bottleneck.
