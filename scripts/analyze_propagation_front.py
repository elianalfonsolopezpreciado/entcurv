#!/usr/bin/env python3
"""Replaces the v1 paper's ad hoc "5% of peak" propagation-front reporting
with: (a) a linear fit of front-vs-step giving a velocity with a standard
error, (b) a sensitivity check across several threshold choices, and
(c) an explicit comparison against the exact causal-cone bound of the
circuit model itself (see the docstring of `causal_bound_velocity` for
why that -- not a continuous-time Lieb-Robinson inequality -- is the
correct ground truth to compare against here).

Usage:
    python scripts/analyze_propagation_front.py --topology ring --size 16 --seed 0 --n-steps 10
"""

from __future__ import annotations

import argparse
import sys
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
THRESHOLDS = [0.01, 0.05, 0.10, 0.25]


def causal_bound_velocity() -> float:
    """The exact causal-cone velocity of this circuit model: 1 graph hop
    per evolution step.

    This is *not* the continuous-time Lieb-Robinson bound (an
    asymptotic, exponentially-suppressed-tail inequality for a local
    Hamiltonian's dynamics) -- it applies to a different setting than the
    one studied here. What we actually have is a discrete brickwork
    circuit built explicitly from matchings (entcurv.dynamics.edge_matchings):
    each evolution step applies gates only to a vertex-disjoint edge set,
    so by construction no gate in step t can connect a qubit to anything
    more than 1 new graph hop away from where it already had support.
    After t steps, the union of all gates applied is confined to a
    subgraph of radius <= t around the source -- an *exact*, deterministic
    light-cone bound for this circuit model, stronger than a Lieb-Robinson
    inequality (which only bounds the commutator's operator norm by an
    exponentially decaying tail beyond the light cone, not an exact zero).
    v_causal = 1 (hop/step) is the correct ground truth to compare the
    empirically measured front velocity against.
    """
    return 1.0


def front_at_threshold(df: pd.DataFrame, frac_of_peak: float) -> pd.DataFrame:
    peak = df["delta_K"].max()
    threshold = max(peak * frac_of_peak, 1e-12)
    rows = []
    for step, sub in df.groupby("step"):
        hit = sub[sub["delta_K"] > threshold]
        front = hit["distance"].max() if len(hit) else np.nan
        rows.append({"step": step, "front": front})
    return pd.DataFrame(rows).sort_values("step")


def fit_velocity(front_df: pd.DataFrame, diameter: int, saturation_frac: float = 0.8):
    """Linear fit of front vs step, restricted to the pre-saturation
    ("ballistic") window -- steps where front < saturation_frac * diameter
    -- since once the front approaches the graph's diameter its growth is
    mechanically capped regardless of the underlying dynamics, and
    including that regime would bias a linear-velocity fit toward zero."""
    usable = front_df.dropna(subset=["front"])
    window = usable[usable["front"] < saturation_frac * diameter]
    if len(window) < 3:
        window = usable  # not enough pre-saturation points; fit everything, flagged by low n
    result = stats.linregress(window["step"], window["front"])
    return {
        "slope": result.slope,
        "stderr": result.stderr,
        "intercept": result.intercept,
        "r_value": result.rvalue,
        "n_points": len(window),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--topology", choices=list(graphs.GENERATORS), default="ring")
    parser.add_argument("--size", type=int, default=16)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--n-steps", type=int, default=10)
    parser.add_argument("--init-layers", type=int, default=2)
    parser.add_argument("--source", type=int, default=0)
    parser.add_argument("--tag", type=str, default=None)
    args = parser.parse_args()

    build = {
        "ring": lambda: graphs.ring(args.size),
    }
    if args.topology != "ring":
        raise SystemExit("this analysis script currently only wires up 'ring' (matches the paper figure); "
                          "extend `build` above for other topologies")
    g = build[args.topology]()
    diameter = args.size // 2

    records = propagation_experiment(
        g, source_node=args.source, seed=args.seed,
        init_layers=args.init_layers, n_steps=args.n_steps,
    )
    df = pd.DataFrame.from_records(records)

    tag = args.tag or f"{args.topology}{args.size}"
    fits = {}
    fronts = {}
    for frac in THRESHOLDS:
        front_df = front_at_threshold(df, frac)
        fronts[frac] = front_df
        fits[frac] = fit_velocity(front_df, diameter)

    v_causal = causal_bound_velocity()

    print(f"=== Propagation-front fit ({args.topology}, N={args.size}, seed={args.seed}) ===")
    print(f"exact causal-cone bound: v_causal = {v_causal:.3f} hops/step (see causal_bound_velocity docstring)")
    print(f"{'threshold':>10} {'n_pts':>6} {'slope (v_eff)':>14} {'stderr':>8} {'r':>6} {'v_eff / v_causal':>16}")
    for frac in THRESHOLDS:
        f = fits[frac]
        ratio = f["slope"] / v_causal
        print(f"{frac:>10.0%} {f['n_points']:>6} {f['slope']:>14.4f} {f['stderr']:>8.4f} {f['r_value']:>6.3f} {ratio:>16.3f}")

    slopes = np.array([fits[frac]["slope"] for frac in THRESHOLDS])
    print(f"\nslope range across thresholds: [{slopes.min():.4f}, {slopes.max():.4f}] "
          f"(spread = {slopes.max()-slopes.min():.4f}, "
          f"{'stable' if slopes.max()-slopes.min() < 0.5 else 'NOT stable'} across threshold choice)")

    RESULTS_DIR.mkdir(exist_ok=True)
    summary_rows = [
        {"threshold": frac, **fits[frac], "v_causal": v_causal, "v_eff_over_v_causal": fits[frac]["slope"] / v_causal}
        for frac in THRESHOLDS
    ]
    summary_df = pd.DataFrame(summary_rows)
    summary_path = RESULTS_DIR / f"front_fit_{tag}.csv"
    summary_df.to_csv(summary_path, index=False)
    print(f"\nsaved {summary_path}")

    fig, ax = plt.subplots(figsize=(7, 5.5))
    cmap = plt.get_cmap("viridis")
    steps_line = np.array([0, args.n_steps])
    ax.plot(steps_line, steps_line * v_causal, "k--", label=f"exact causal bound (v={v_causal:.0f})", zorder=1)
    for i, frac in enumerate(THRESHOLDS):
        color = cmap(i / max(1, len(THRESHOLDS) - 1))
        front_df = fronts[frac].dropna(subset=["front"])
        ax.scatter(front_df["step"], front_df["front"], color=color, s=25, zorder=3)
        f = fits[frac]
        fit_steps = np.array([0, args.n_steps])
        ax.plot(fit_steps, f["intercept"] + f["slope"] * fit_steps, color=color,
                 label=f"{frac:.0%} threshold: v={f['slope']:.2f}±{f['stderr']:.2f}", zorder=2)
    ax.axhline(diameter, color="gray", linestyle=":", label=f"ring diameter ({diameter})")
    ax.set_xlabel("evolution step $t$")
    ax.set_ylabel("propagation front (graph hops)")
    ax.set_title(f"Propagation front: linear fit vs. threshold choice ({args.topology}, N={args.size})")
    ax.legend(fontsize=7, loc="upper left")
    fig.tight_layout()
    png_path = RESULTS_DIR / f"front_fit_{tag}.png"
    fig.savefig(png_path, dpi=150)
    print(f"saved {png_path}")


if __name__ == "__main__":
    main()
