#!/usr/bin/env python3
"""Calibrates K_v against the exact ground state of the critical
transverse-field Ising chain, comparing to the independently-known
Calabrese-Cardy CFT entanglement-scaling law -- the paper's strongest
calibration target, closest to "a state with known bulk geometry" in the
sense the literature this paper engages with uses that phrase.

Produces:
  - results/critical_chain_central_charge_fit.csv  (fitted c/3 vs N)
  - results/critical_chain_kv_vs_cft.csv            (K_v: exact vs CFT-formula)
  - paper_latex_source/paper/figures/critical_chain_calibration.png

Usage:
    python scripts/critical_chain_calibration.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from entcurv.critical_chain import calabrese_cardy_entropy, tfim_ground_state
from entcurv.curvature import MAX_SUBSYSTEM_QUBITS, ball, entropic_curvature
from entcurv.entropy import entropy_of_subset
from entcurv.graphs import ring

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"
FIGURES_DIR = Path(__file__).resolve().parent.parent / "paper_latex_source" / "paper" / "figures"


def central_charge_fit(sizes: list[int]) -> pd.DataFrame:
    rows = []
    for n in sizes:
        g = ring(n)
        state = tfim_ground_state(g)
        xs, ys = [], []
        for length in range(1, min(n // 2, MAX_SUBSYSTEM_QUBITS) + 1):
            S = entropy_of_subset(state, list(range(length)))
            x = math.log2((n / math.pi) * math.sin(math.pi * length / n))
            xs.append(x)
            ys.append(S)
        slope, intercept = np.polyfit(xs, ys, 1)
        rows.append({"N": n, "fitted_c_over_3": slope, "expected_c_over_3": 1 / 6, "intercept": intercept})
    return pd.DataFrame(rows)


def kv_vs_cft(n: int, radii: list[int]) -> pd.DataFrame:
    g = ring(n)
    state = tfim_ground_state(g)
    v0 = 0
    rows = []
    for r in radii:
        if len(ball(g, v0, r + 1)) > MAX_SUBSYSTEM_QUBITS:
            continue
        lengths = [2 * (r - 1) + 1, 2 * r + 1, 2 * (r + 1) + 1]
        if lengths[2] >= n:
            continue
        cft_vals = [calabrese_cardy_entropy(n, l) for l in lengths]
        k_cft = cft_vals[2] - 2 * cft_vals[1] + cft_vals[0]
        k_exact = entropic_curvature(state, v0, r)
        rows.append({"N": n, "r": r, "K_v_exact": k_exact, "K_v_cft": k_cft, "abs_diff": abs(k_exact - k_cft)})
    return pd.DataFrame(rows)


def main() -> None:
    RESULTS_DIR.mkdir(exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    sizes = [10, 12, 14, 16, 18]
    cc_df = central_charge_fit(sizes)
    cc_df.to_csv(RESULTS_DIR / "critical_chain_central_charge_fit.csv", index=False)
    print("=== Central charge fit (fitted slope should -> 1/6 = 0.1667 as N grows) ===")
    print(cc_df.to_string(index=False))

    kv_df = kv_vs_cft(18, radii=[1, 2, 3, 4, 5, 6, 7, 8])
    kv_df.to_csv(RESULTS_DIR / "critical_chain_kv_vs_cft.csv", index=False)
    print("\n=== K_v: entcurv exact vs. Calabrese-Cardy-formula prediction (N=18) ===")
    print(kv_df.to_string(index=False))

    n_uniform = 16
    g = ring(n_uniform)
    state = tfim_ground_state(g)
    kv_all_nodes = [entropic_curvature(state, v, 1) for v in g.nodes()]
    print(f"\nK_v(r=1) across all {n_uniform} nodes: "
          f"mean={np.mean(kv_all_nodes):.6f} std={np.std(kv_all_nodes):.2e} "
          f"(std should be ~machine-precision: translation invariance)")

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    ax = axes[0]
    ax.plot(cc_df["N"], cc_df["fitted_c_over_3"], "o-", color="crimson", label="fitted from entcurv")
    ax.axhline(1 / 6, color="black", linestyle="--", label="exact CFT value (c/3, c=1/2)")
    ax.set_xlabel("chain length $N$")
    ax.set_ylabel(r"fitted slope of $S(\ell)$ vs. $\log_2[(N/\pi)\sin(\pi\ell/N)]$")
    ax.set_title("Fitted central charge converges to the exact CFT value")
    ax.legend(fontsize=8)

    ax2 = axes[1]
    ax2.plot(kv_df["r"], kv_df["K_v_exact"], "o-", color="crimson", label="$K_v$ (entcurv, exact)")
    ax2.plot(kv_df["r"], kv_df["K_v_cft"], "s--", color="black", label="$K_v$ (Calabrese-Cardy formula)")
    ax2.set_xlabel("radius $r$")
    ax2.set_ylabel("$K_v(r)$ (bits)")
    ax2.set_title(f"$K_v$ on the critical chain vs. the CFT prediction ($N={18}$)")
    ax2.legend(fontsize=8)

    fig.tight_layout()
    out = FIGURES_DIR / "critical_chain_calibration.png"
    fig.savefig(out, dpi=150)
    print(f"\nsaved {out}")


if __name__ == "__main__":
    main()
