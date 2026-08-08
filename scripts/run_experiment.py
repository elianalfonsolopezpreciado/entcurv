#!/usr/bin/env python3
"""Run the entanglement-curvature propagation experiment on a chosen graph
topology and save the raw data + summary plots to results/.

Usage:
    python scripts/run_experiment.py --topology ring --size 10 --seed 0
    python scripts/run_experiment.py --topology square --rows 4 --cols 4
    python scripts/run_experiment.py --topology tree --depth 3
    python scripts/run_experiment.py --topology er --size 14 --p 0.25
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from entcurv import graphs
from entcurv.dynamics import propagation_experiment

RESULTS_DIR = Path(__file__).resolve().parent.parent / "results"


def build_graph(args: argparse.Namespace):
    if args.topology == "ring":
        return graphs.ring(args.size)
    if args.topology == "square":
        return graphs.square_lattice(args.rows, args.cols)
    if args.topology == "tree":
        return graphs.binary_tree(args.depth)
    if args.topology == "er":
        return graphs.erdos_renyi(args.size, args.p, seed=args.seed)
    if args.topology == "regular":
        return graphs.random_regular(args.size, args.degree, seed=args.seed)
    raise ValueError(f"unknown topology {args.topology}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--topology", choices=list(graphs.GENERATORS) + ["square"], default="ring")
    parser.add_argument("--size", type=int, default=10, help="node count (ring/er/regular)")
    parser.add_argument("--rows", type=int, default=3)
    parser.add_argument("--cols", type=int, default=4)
    parser.add_argument("--depth", type=int, default=3)
    parser.add_argument("--p", type=float, default=0.25, help="Erdos-Renyi edge probability")
    parser.add_argument("--degree", type=int, default=3, help="regular graph degree")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--init-layers", type=int, default=2)
    parser.add_argument("--n-steps", type=int, default=6)
    parser.add_argument("--curvature-radius", type=int, default=1)
    parser.add_argument("--source", type=int, default=None, help="source node (default: graph center-ish, node 0)")
    parser.add_argument("--tag", type=str, default=None, help="output filename tag (default: topology)")
    args = parser.parse_args()

    g = build_graph(args)
    source = args.source if args.source is not None else 0
    if source not in g.nodes():
        source = list(g.nodes())[0]

    tag = args.tag or args.topology
    print(f"[run_experiment] topology={args.topology} nodes={g.number_of_nodes()} "
          f"edges={g.number_of_edges()} source={source} seed={args.seed}")

    records = propagation_experiment(
        g,
        source_node=source,
        seed=args.seed,
        init_layers=args.init_layers,
        n_steps=args.n_steps,
        curvature_radius=args.curvature_radius,
    )
    df = pd.DataFrame.from_records(records)

    RESULTS_DIR.mkdir(exist_ok=True)
    csv_path = RESULTS_DIR / f"propagation_{tag}.csv"
    df.to_csv(csv_path, index=False)
    print(f"[run_experiment] saved data -> {csv_path} ({len(df)} rows)")

    make_plots(df, tag, args.n_steps)


def make_plots(df: pd.DataFrame, tag: str, n_steps: int) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    ax = axes[0]
    steps_to_show = sorted(df["step"].unique())
    cmap = plt.get_cmap("viridis")
    for i, step in enumerate(steps_to_show):
        sub = df[df["step"] == step]
        grouped = sub.groupby("distance")["delta_K"].mean().reset_index()
        color = cmap(i / max(1, len(steps_to_show) - 1))
        ax.plot(grouped["distance"], grouped["delta_K"], marker="o", color=color, label=f"t={step}")
    ax.set_xlabel("graph distance from perturbation source")
    ax.set_ylabel(r"mean $|\Delta K_v(t)|$")
    ax.set_title(f"Curvature-perturbation propagation ({tag})")
    ax.legend(fontsize=7, ncol=2)

    ax2 = axes[1]
    threshold = max(df["delta_K"].max() * 0.05, 1e-9)
    fronts = []
    for step in steps_to_show:
        sub = df[(df["step"] == step) & (df["delta_K"] > threshold)]
        front = sub["distance"].max() if len(sub) else float("nan")
        fronts.append(front)
    ax2.plot(steps_to_show, fronts, marker="s", color="darkred")
    ax2.set_xlabel("evolution step (brickwork layers)")
    ax2.set_ylabel(f"max distance with delta_K > {threshold:.2e}")
    ax2.set_title("Effective propagation front")

    fig.tight_layout()
    png_path = RESULTS_DIR / f"propagation_{tag}.png"
    fig.savefig(png_path, dpi=150)
    print(f"[run_experiment] saved plot -> {png_path}")


if __name__ == "__main__":
    main()
