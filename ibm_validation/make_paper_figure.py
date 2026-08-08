"""Builds the publication figure for the real-hardware validation section
of the paper, from the saved CSV of a completed real-hardware run."""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

PAPER_FIGURES = Path(__file__).resolve().parent.parent / "paper_latex_source" / "paper" / "figures"


def make_figure(csv_path: str) -> None:
    df = pd.read_csv(csv_path)

    piv = df.pivot_table(index=["step", "node"], columns="quenched", values=["z_ideal", "z_real_hardware"])
    piv.columns = ["_".join([c[0], "q" if c[1] else "c"]) for c in piv.columns]
    piv = piv.reset_index()
    piv["delta_ideal"] = (piv["z_ideal_q"] - piv["z_ideal_c"]).abs()
    piv["delta_real"] = (piv["z_real_hardware_q"] - piv["z_real_hardware_c"]).abs()

    by_step = piv.groupby("step")[["delta_ideal", "delta_real"]].mean().reset_index()
    corr = piv["delta_ideal"].corr(piv["delta_real"])

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    ax = axes[0]
    ax.plot(by_step["step"], by_step["delta_ideal"], marker="o", color="black",
             label=r"ideal (exact statevector)")
    ax.plot(by_step["step"], by_step["delta_real"], marker="s", color="crimson",
             label="real hardware (ibm_marrakesh)")
    ax.set_xlabel("evolution step $t$")
    ax.set_ylabel(r"mean $|\Delta Z_v(t)|$ over nodes")
    ax.set_title("Perturbation-response signal: ideal vs. real hardware")
    ax.legend(fontsize=8)
    ax.set_xticks(by_step["step"])

    ax2 = axes[1]
    ax2.scatter(piv["delta_ideal"], piv["delta_real"], color="crimson", edgecolor="black", s=40, zorder=3)
    lims = [0, max(piv["delta_ideal"].max(), piv["delta_real"].max()) * 1.05]
    ax2.plot(lims, lims, "--", color="gray", zorder=1, label="$y=x$")
    ax2.set_xlim(lims)
    ax2.set_ylim(lims)
    ax2.set_xlabel(r"ideal $\Delta Z_v(t)$")
    ax2.set_ylabel(r"real-hardware $\Delta Z_v(t)$")
    ax2.set_title(f"Signal preserved under noise (Pearson $r={corr:.3f}$)")
    ax2.legend(fontsize=8)

    fig.tight_layout()
    PAPER_FIGURES.mkdir(exist_ok=True, parents=True)
    out = PAPER_FIGURES / "ibm_hardware_validation.png"
    fig.savefig(out, dpi=150)
    print(f"saved {out}")
    print(by_step)
    print(f"Pearson r = {corr:.4f}")


if __name__ == "__main__":
    make_figure(sys.argv[1])
