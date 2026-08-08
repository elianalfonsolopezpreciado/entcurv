# Contributing

This is a small research codebase, not a framework — contributions that
add a well-scoped, tested capability are very welcome; contributions that
add configurability or abstraction "just in case" are not, in keeping
with the project's own style (see every module's docstrings for the
reasoning behind the choices already made).

## Before you start

1. Read [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and
   [docs/PHYSICS_MODEL.md](docs/PHYSICS_MODEL.md) — most design decisions
   here (exact statevectors over bond-dimension truncation, matching-based
   evolution steps, the paired control/quenched measurement) exist for
   specific, documented reasons. If you're about to change one, check
   whether the reason still applies to your use case.
2. Check [docs/ROADMAP.md](docs/ROADMAP.md) for a prioritized list of
   known gaps — it's the best place to find something concretely useful
   to work on, including the honest note about which paper figures don't
   yet have a committed reproduction script
   ([docs/REPRODUCING_THE_PAPER.md](docs/REPRODUCING_THE_PAPER.md)).

## Workflow

```bash
git clone https://github.com/elianalfonsolopezpreciado/entcurv.git
cd entcurv
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest tests/ -v   # should be 21 passed before you change anything
```

Make your change, then:

- **If you touched `entcurv/`**: add or update a test in `tests/`
  following the existing pattern (see [docs/TESTING.md](docs/TESTING.md),
  "Adding a new test") — prefer asserting an invariant (unitarity,
  reproducibility, a known closed-form value) over a specific numeric
  output.
- **If you touched `ibm_validation/`**: rerun
  `python -m ibm_validation.local_check` and
  `python -m ibm_validation.noisy_rehearsal` (both free) and confirm they
  still pass before considering submitting anything to real hardware —
  see [docs/IBM_QUANTUM_VALIDATION.md](docs/IBM_QUANTUM_VALIDATION.md).
  **Do not submit real-hardware jobs as part of routine development** —
  the monthly free-tier budget (10 QPU-minutes) is shared reasoning
  budget for anyone using this repo's token, not a CI resource.
- **If you touched anything the paper describes**: check whether
  `paper_latex_source/paper/paper.tex` needs a corresponding update, and
  whether the change affects
  [docs/REPRODUCING_THE_PAPER.md](docs/REPRODUCING_THE_PAPER.md)'s
  mapping.

Run the full test suite once more (`pytest tests/ -v`) before opening a
pull request, and describe in the PR what invariant or behavior your new
test(s) check.

## Reporting issues

Open a GitHub issue. For a numerical/scientific discrepancy (e.g. "I
reran X with seed Y and got a different curvature map"), please include:
the exact command, your Python/NumPy/NetworkX versions, and the seed —
almost everything in `entcurv/` is deterministic from a seed (see
[docs/PHYSICS_MODEL.md](docs/PHYSICS_MODEL.md) §7), so a mismatch is
either an environment difference (e.g. a BLAS backend affecting
eigenvalue ordering at the `1e-10` level) or a real bug, and the seed is
what lets us tell which.
