"""Builds the publication figure for the pre-registered 20-seed Pilot 1
(Z_v) replication, from the saved CSV of the completed real-hardware run.
Mirrors the structure of the Pilot 2 multi-seed figure."""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

PAPER_FIGURES = Path(__file__).resolve().parent.parent / "paper_latex_source" / "paper" / "figures"


def make_figure(csv_path: str) -> None:
    df = pd.read_csv(csv_path)

    piv = df.pivot_table(index=["seed", "step", "node"], columns="quenched",
                          values=["z_ideal", "z_real_hardware"])
    piv.columns = ["_".join([c[0], "q" if c[1] else "c"]) for c in piv.columns]
    piv = piv.reset_index()
    piv["delta_ideal"] = piv["z_ideal_q"] - piv["z_ideal_c"]
    piv["delta_real"] = piv["z_real_hardware_q"] - piv["z_real_hardware_c"]

    r_pooled, p_pooled = stats.pearsonr(piv["delta_ideal"], piv["delta_real"])

    per_seed_r = []
    per_seed_slope = []
    for seed, g in piv.groupby("seed"):
        r, p = stats.pearsonr(g["delta_ideal"], g["delta_real"])
        slope, intercept, _, _, _ = stats.linregress(g["delta_ideal"], g["delta_real"])
        per_seed_r.append(r)
        per_seed_slope.append(slope)
    per_seed_r = np.array(per_seed_r)
    per_seed_slope = np.array(per_seed_slope)

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    ax = axes[0]
    ax.scatter(piv["delta_ideal"], piv["delta_real"], color="crimson", edgecolor="black",
               s=25, alpha=0.6, zorder=3)
    lims = [min(piv["delta_ideal"].min(), piv["delta_real"].min()) - 0.05,
            max(piv["delta_ideal"].max(), piv["delta_real"].max()) * 1.05]
    ax.plot(lims, lims, "--", color="gray", zorder=1, label="$y=x$")
    ax.set_xlim(lims)
    ax.set_ylim(lims)
    ax.set_xlabel(r"ideal $\Delta Z_v(t)$")
    ax.set_ylabel(r"real-hardware $\Delta Z_v(t)$")
    ax.set_title(f"20-seed replication: all 400 (seed, node, step)\npoints, pooled $r={r_pooled:.3f}$")
    ax.legend(fontsize=8)

    ax2 = axes[1]
    ax2.hist(per_seed_r, bins=10, color="steelblue", edgecolor="black", alpha=0.85)
    ax2.axvline(0.945, color="crimson", linestyle=":", linewidth=2,
                label="single-seed pilot ($r=0.945$)")
    ax2.axvline(per_seed_r.mean(), color="black", linestyle="-", linewidth=1.5,
                label=f"replication mean ({per_seed_r.mean():.3f})")
    ax2.set_xlabel("per-seed Pearson $r$")
    ax2.set_ylabel("count (of 20 seeds)")
    ax2.set_title("Per-seed correlation is uniformly high")
    ax2.legend(fontsize=8)

    fig.tight_layout()
    PAPER_FIGURES.mkdir(exist_ok=True, parents=True)
    out = PAPER_FIGURES / "z_multiseed_validation.png"
    fig.savefig(out, dpi=150)

    print(f"saved {out}")
    print(f"pooled: r={r_pooled:.4f}, p={p_pooled:.4g}, n={len(piv)}")
    print(f"per-seed r: mean={per_seed_r.mean():.4f}, std={per_seed_r.std():.4f}, "
          f"min={per_seed_r.min():.4f}, max={per_seed_r.max():.4f}")
    print(f"per-seed compression slope: mean={per_seed_slope.mean():.4f}, std={per_seed_slope.std():.4f}")
    errs = (df["z_real_hardware"] - df["z_ideal"]).abs()
    print(f"mean |Z_real - Z_ideal| = {errs.mean():.4f}, max = {errs.max():.4f}")


if __name__ == "__main__":
    make_figure(sys.argv[1])
