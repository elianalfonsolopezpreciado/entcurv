#!/usr/bin/env python3
"""Expanded statistical campaign, replacing v1's single-run illustrations
with: (1) ~100 seeds per topology (vs. 20 in v1) with front-vs-step means
and standard errors, (2) a Kolmogorov-Smirnov test comparing front
distributions between topologies at matched steps, and (3) a ring
size-scaling sweep (N=8..18, many seeds each) with a regression test of
whether the early-time front slope depends on N.

This also closes two of the reproducibility gaps flagged in
docs/REPRODUCING_THE_PAPER.md (v1): the multi-seed statistics figure and
the size-scaling table/figure previously had no committed script.

Usage:
    python scripts/run_statistics_campaign.py --n-seeds 100
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from entcurv import graphs
from entcurv.dynamics import propagation_experiment

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"


def front_vs_step(records, n_steps: int, frac_of_peak: float = 0.05) -> dict[int, float]:
    df = pd.DataFrame.from_records(records)
    if df.empty:
        return {t: np.nan for t in range(n_steps + 1)}
    peak = df["delta_K"].max()
    threshold = max(peak * frac_of_peak, 1e-12)
    out = {}
    for step in range(n_steps + 1):
        sub = df[(df["step"] == step) & (df["delta_K"] > threshold)]
        out[step] = sub["distance"].max() if len(sub) else np.nan
    return out


def run_topology_statistics(n_seeds: int, n_steps: int) -> pd.DataFrame:
    topologies = {
        "ring12": lambda seed: (graphs.ring(12), 0),
        "square3x3": lambda seed: (graphs.square_lattice(3, 3), 0),
        "er10_p0.3": lambda seed: (graphs.erdos_renyi(10, 0.3, seed=seed), 0),
    }
    rows = []
    for name, builder in topologies.items():
        for seed in range(n_seeds):
            g, source = builder(seed)
            if source not in g.nodes():
                source = list(g.nodes())[0]
            records = propagation_experiment(g, source_node=source, seed=seed, init_layers=2, n_steps=n_steps)
            fronts = front_vs_step(records, n_steps)
            for step, front in fronts.items():
                rows.append({"topology": name, "seed": seed, "step": step, "front": front})
    return pd.DataFrame(rows)


def ks_tests(df: pd.DataFrame, step: int) -> pd.DataFrame:
    topos = sorted(df["topology"].unique())
    rows = []
    for i in range(len(topos)):
        for j in range(i + 1, len(topos)):
            a = df[(df["topology"] == topos[i]) & (df["step"] == step)]["front"].dropna()
            b = df[(df["topology"] == topos[j]) & (df["step"] == step)]["front"].dropna()
            if len(a) < 2 or len(b) < 2:
                continue
            stat, p = stats.ks_2samp(a, b)
            rows.append({"topology_a": topos[i], "topology_b": topos[j], "step": step,
                         "ks_stat": stat, "p_value": p, "n_a": len(a), "n_b": len(b)})
    return pd.DataFrame(rows)


def run_size_scaling(sizes: list[int], n_seeds: int, n_steps: int) -> pd.DataFrame:
    rows = []
    for n in sizes:
        g = graphs.ring(n)
        for seed in range(n_seeds):
            records = propagation_experiment(g, source_node=0, seed=seed, init_layers=2, n_steps=n_steps)
            fronts = front_vs_step(records, n_steps)
            for step, front in fronts.items():
                rows.append({"N": n, "seed": seed, "step": step, "front": front})
    return pd.DataFrame(rows)


def fit_slope_per_seed(df: pd.DataFrame, group_cols: list[str], max_step_frac: float = 0.6, n_steps: int = 6):
    """Per-(group) linear fit of front vs step, restricted to early steps
    (step <= max_step_frac * n_steps) to stay in the pre-saturation regime."""
    cutoff = max(2, int(max_step_frac * n_steps))
    rows = []
    for key, sub in df.groupby(group_cols):
        sub = sub[(sub["step"] <= cutoff)].dropna(subset=["front"])
        if len(sub) < 3:
            continue
        result = stats.linregress(sub["step"], sub["front"])
        row = dict(zip(group_cols, key if isinstance(key, tuple) else (key,)))
        row["slope"] = result.slope
        row["stderr"] = result.stderr
        row["n_points"] = len(sub)
        rows.append(row)
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n-seeds", type=int, default=100)
    parser.add_argument("--n-steps", type=int, default=6)
    parser.add_argument("--size-scaling-seeds", type=int, default=50)
    parser.add_argument("--sizes", type=int, nargs="+", default=[8, 10, 12, 14, 16, 18])
    args = parser.parse_args()

    RESULTS_DIR.mkdir(exist_ok=True)

    print(f"=== Multi-seed topology statistics ({args.n_seeds} seeds/topology) ===")
    t0 = time.time()
    topo_df = run_topology_statistics(args.n_seeds, args.n_steps)
    topo_df.to_csv(RESULTS_DIR / "statistics_v2_raw.csv", index=False)
    print(f"  {len(topo_df)} records in {time.time()-t0:.1f}s")

    summary = topo_df.groupby(["topology", "step"])["front"].agg(["mean", "std", "count"]).reset_index()
    summary["sem"] = summary["std"] / np.sqrt(summary["count"])
    summary.to_csv(RESULTS_DIR / "statistics_v2_summary.csv", index=False)
    print(summary.to_string(index=False))

    print(f"\n=== KS tests between topologies (at step {args.n_steps // 2}) ===")
    ks_df = ks_tests(topo_df, step=args.n_steps // 2)
    ks_df.to_csv(RESULTS_DIR / "statistics_v2_ks_tests.csv", index=False)
    print(ks_df.to_string(index=False))

    fig, ax = plt.subplots(figsize=(7, 5.5))
    cmap = plt.get_cmap("viridis")
    for i, (topo, sub) in enumerate(summary.groupby("topology")):
        color = cmap(i / max(1, summary["topology"].nunique() - 1))
        ax.errorbar(sub["step"], sub["mean"], yerr=sub["sem"], marker="o", color=color,
                     capsize=3, label=f"{topo} (n={args.n_seeds})")
    ax.set_xlabel("evolution step")
    ax.set_ylabel("propagation front (mean ± SEM, graph hops)")
    ax.set_title(f"Propagation front across topologies ({args.n_seeds} seeds each)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "statistics_v2_summary.png", dpi=150)
    print(f"\nsaved {RESULTS_DIR / 'statistics_v2_summary.png'}")

    print(f"\n=== Ring size-scaling ({args.size_scaling_seeds} seeds x {len(args.sizes)} sizes) ===")
    t0 = time.time()
    size_df = run_size_scaling(args.sizes, args.size_scaling_seeds, args.n_steps)
    size_df.to_csv(RESULTS_DIR / "size_scaling_v2_raw.csv", index=False)
    print(f"  {len(size_df)} records in {time.time()-t0:.1f}s")

    per_seed_slopes = fit_slope_per_seed(size_df, ["N", "seed"], n_steps=args.n_steps)
    per_seed_slopes.to_csv(RESULTS_DIR / "size_scaling_v2_slopes.csv", index=False)

    slope_by_n = per_seed_slopes.groupby("N")["slope"].agg(["mean", "std", "count"]).reset_index()
    print(slope_by_n.to_string(index=False))

    reg = stats.linregress(per_seed_slopes["N"], per_seed_slopes["slope"])
    print(f"\nregression of per-seed early-time slope vs N:")
    print(f"  slope-of-slopes = {reg.slope:.5f} +/- {reg.stderr:.5f} (hops/step per unit N)")
    print(f"  p-value (H0: slope-of-slopes = 0, i.e. front velocity independent of N) = {reg.pvalue:.4f}")
    print(f"  r^2 = {reg.rvalue**2:.4f}")
    with open(RESULTS_DIR / "size_scaling_v2_regression.txt", "w") as f:
        f.write(f"slope_of_slopes={reg.slope}\nstderr={reg.stderr}\npvalue={reg.pvalue}\nr_squared={reg.rvalue**2}\n")

    fig2, ax2 = plt.subplots(figsize=(7, 5.5))
    cmap = plt.get_cmap("viridis")
    ns = sorted(size_df["N"].unique())
    for i, n in enumerate(ns):
        sub = size_df[size_df["N"] == n].groupby("step")["front"].mean().reset_index()
        color = cmap(i / max(1, len(ns) - 1))
        ax2.plot(sub["step"], sub["front"], marker="o", color=color, label=f"N={n}")
    ax2.set_xlabel("evolution step")
    ax2.set_ylabel(f"propagation front (mean over {args.size_scaling_seeds} seeds)")
    ax2.set_title("Size scaling: front vs. step")
    ax2.legend(fontsize=7, ncol=2)
    fig2.tight_layout()
    fig2.savefig(RESULTS_DIR / "size_scaling_v2.png", dpi=150)
    print(f"\nsaved {RESULTS_DIR / 'size_scaling_v2.png'}")


if __name__ == "__main__":
    main()
