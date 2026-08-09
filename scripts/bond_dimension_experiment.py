#!/usr/bin/env python3
"""Bond-dimension-truncation experiment on an open 1D chain: entropy
recoverable at the midpoint cut under the optimal rank-chi (Eckart-Young)
approximation of the exact state, for brickwork circuits of increasing
depth. Closes the last of v1's four documented reproducibility gaps (see
docs/REPRODUCING_THE_PAPER.md) -- deliberately a small, direct
`numpy.linalg.svd` truncation, not a general bond-dimension-limited
contraction *engine* (that remains out of scope; see
docs/ROADMAP.md item 2 and the paper's Section 4.5).

Usage:
    python scripts/bond_dimension_experiment.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from entcurv.dynamics import edge_matchings
from entcurv.entropy import entropy_of_subset
from entcurv.graphs import path
from entcurv.linalg import haar_random_unitary
from entcurv.states import NetworkState

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
FIGURES_DIR = Path(__file__).resolve().parent.parent / "paper_latex_source" / "paper" / "figures"

CHIS = [1, 2, 4, 8, 16, 32, 64]


def truncated_entropy(psi: np.ndarray, n: int, cut: int, chi: int) -> float:
    """Entropy of the optimal rank-chi (Eckart-Young) approximation of
    the bipartition at ``cut`` (first ``cut`` qubits vs. the rest)."""
    m = psi.reshape(2**cut, 2 ** (n - cut))
    s = np.linalg.svd(m, compute_uv=False)
    p = s**2
    p = p[np.argsort(p)[::-1]][:chi]
    p = p / p.sum()
    p = p[p > 1e-14]
    return float(-np.sum(p * np.log2(p)))


def main() -> None:
    n = 12
    cut = n // 2  # midpoint: 6 qubits each side, max Schmidt rank 2**6=64
    depths_to_report = [1, 2, 4, 8, 16, 24]
    seed = 0

    g = path(n)
    color_classes = edge_matchings(g)
    num_colors = len(color_classes)
    rng = np.random.default_rng(seed)
    state = NetworkState(g)

    rows = []
    step = 0
    max_depth = max(depths_to_report)
    while step < max_depth:
        edges = color_classes[step % num_colors]
        for a, b in edges:
            u = haar_random_unitary(4, rng)
            state.apply_edge_gate(a, b, u)
        step += 1
        if step in depths_to_report:
            exact_S = entropy_of_subset(state, list(range(cut)))
            row = {"depth": step, "exact": exact_S}
            for chi in CHIS:
                row[f"chi_{chi}"] = truncated_entropy(state.psi, n, cut, chi)
            rows.append(row)
            print(f"depth={step}: exact S={exact_S:.4f}  " +
                  "  ".join(f"chi={c}:{row[f'chi_{c}']:.4f}" for c in CHIS))

    df = pd.DataFrame(rows)
    RESULTS_DIR.mkdir(exist_ok=True)
    df.to_csv(RESULTS_DIR / "bond_dimension_v2.csv", index=False)
    print(f"\nsaved {RESULTS_DIR / 'bond_dimension_v2.csv'}")

    fig, ax = plt.subplots(figsize=(7, 5.5))
    cmap = plt.get_cmap("viridis")
    for i, depth in enumerate(depths_to_report):
        row = df[df["depth"] == depth].iloc[0]
        ys = [row[f"chi_{c}"] for c in CHIS]
        color = cmap(i / max(1, len(depths_to_report) - 1))
        ax.plot(CHIS, ys, marker="o", color=color, label=f"depth={depth}")
        ax.axhline(row["exact"], color=color, linestyle=":", linewidth=1)
    ax.set_xscale("log", base=2)
    ax.set_xlabel(r"bond dimension $\chi$")
    ax.set_ylabel("entropy recoverable at the midpoint cut (bits)")
    ax.set_title("Bond-dimension truncation, open 12-qubit chain (dotted = exact)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    out = FIGURES_DIR / "bond_dimension_v2.png"
    fig.savefig(out, dpi=150)
    print(f"saved {out}")


if __name__ == "__main__":
    main()
