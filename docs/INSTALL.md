# Installation

`entcurv` is pure Python + NumPy for the core physics; the real-hardware
validation pipeline (`ibm_validation/`) additionally needs Qiskit. Both work
on Linux, macOS, and Windows.

## Requirements

- Python 3.10+ (uses `from __future__ import annotations` and modern typing
  syntax like `list[float]`, `dict[int, float]`)
- ~200 MB disk for dependencies; ~15 MB disk for the repo itself
- No GPU required (nothing in `entcurv` uses one); no special hardware
  required for `ibm_validation`'s local-simulation stages. Only the final,
  optional real-hardware submission step needs an IBM Quantum account.

## 1. Get the code

```bash
git clone https://github.com/elianalfonsolopezpreciado/entcurv.git
cd entcurv
```

## 2. Create a virtual environment (recommended, not required)

Linux / macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Windows (Git Bash):

```bash
python -m venv .venv
source .venv/Scripts/activate
```

## 3. Install dependencies

Core physics model only (graphs, states, entropy, curvature, dynamics,
plotting, tests):

```bash
pip install -r requirements.txt
```

This installs `numpy`, `networkx`, `matplotlib`, `pandas`, `pytest`, and
(as of this repo) `qiskit`, `qiskit-aer`, `qiskit-ibm-runtime` for the
optional hardware-validation pipeline — see the comment block at the
bottom of `requirements.txt` if you want to skip those and only run the
classical model; they are not imported by anything under `entcurv/`,
`scripts/`, or `tests/`, only by `ibm_validation/`.

## 4. Verify the install

```bash
pytest tests/ -v
```

You should see 21 passed. This is the fastest way to confirm NumPy,
NetworkX, and the package itself are wired up correctly — it runs in well
under a second and touches every module in `entcurv/`.

## 5. Run your first experiment

```bash
python scripts/run_experiment.py --topology ring --size 16 --seed 0 --n-steps 10
```

This writes `results/propagation_ring.csv` and
`results/propagation_ring.png`. See
[docs/RUNNING_EXPERIMENTS.md](RUNNING_EXPERIMENTS.md) for the full CLI
reference and more example commands.

## 6. (Optional) Set up the IBM Quantum hardware pipeline

Only needed if you want to rerun or extend the real-hardware validation
in `ibm_validation/` (Section 6 of the paper). Requires a free IBM Quantum
account. See [docs/IBM_QUANTUM_VALIDATION.md](IBM_QUANTUM_VALIDATION.md)
for the full walkthrough, including the token setup and the free-tier
budget considerations (10 QPU-minutes/month).

Quick version:

```bash
# create your own .env in the repo root (gitignored, never commit it)
echo "IBM_QUANTUM_TOKEN=<your token from quantum.ibm.com>" > .env

python -m ibm_validation.local_check        # free, local, ~seconds
python -m ibm_validation.noisy_rehearsal    # free, local, previews real-device noise
# only once you're happy with the above:
python -c "from ibm_validation.submit_real import submit; submit(confirm=True)"
```

## Troubleshooting

- **`ModuleNotFoundError: No module named 'entcurv'`** when running a
  script directly: run it as a module from the repo root
  (`python -m scripts.run_experiment ...`) or ensure you're invoking it
  with the repo root on `PYTHONPATH` — `scripts/run_experiment.py`
  already inserts the repo root into `sys.path` itself, so
  `python scripts/run_experiment.py ...` from the repo root works as-is.
- **`MemoryError` / process killed** on a large `--size`: you've hit
  `MAX_NETWORK_QUBITS = 18` or `MAX_SUBSYSTEM_QUBITS = 13` territory (see
  [docs/PHYSICS_MODEL.md](PHYSICS_MODEL.md)); `entcurv` will raise a clear
  `ValueError` before allocating anything unreasonable, so if you see a
  raw `MemoryError` instead, you've likely gone through a code path that
  bypasses those checks (e.g. calling `entropy_of_subset` directly on a
  hand-built oversized region) rather than the checked public API.
- **`ibm_validation` import errors** (`ModuleNotFoundError: qiskit`):
  install the optional extras with `pip install qiskit qiskit-aer
  qiskit-ibm-runtime` (already included in `requirements.txt`).
