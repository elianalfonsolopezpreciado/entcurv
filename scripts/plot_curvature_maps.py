#!/usr/bin/env python3
"""Regenerates the curvature-map figures with a continuous colormap and
an explicit colorbar (bits) -- v1's figures were produced by
uncommitted code (see docs/REPRODUCING_THE_PAPER.md); this script closes
that reproducibility gap and improves the figure quality at the same
time (issue raised in review: discrete ~5-color maps with no colorbar
units).

Usage:
    python scripts/plot_curvature_maps.py --seed 0
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from entcurv.curvature import curvature_map
from entcurv.graphs import ring, square_lattice
from entcurv.states import NetworkState

FIGURES_DIR = Path(__file__).resolve().parent.parent / "paper_latex_source" / "paper" / "figures"


def plot_one(ax, g, kmap, layout, title):
    nodes = list(g.nodes())
    values = [kmap.get(v, np.nan) for v in nodes]
    vmin, vmax = min(kmap.values()), max(kmap.values())
    nx.draw_networkx_edges(g, layout, ax=ax, edge_color="lightgray", width=1.2)
    sc = nx.draw_networkx_nodes(
        g, layout, ax=ax, nodelist=nodes, node_color=values, cmap="viridis",
        vmin=vmin, vmax=vmax, node_size=380, edgecolors="black", linewidths=0.6,
    )
    nx.draw_networkx_labels(g, layout, ax=ax, font_size=7, font_color="white")
    ax.set_title(title)
    ax.set_axis_off()
    cbar = plt.colorbar(sc, ax=ax, fraction=0.046, pad=0.04)
    cbar.set_label(r"$K_v$ (bits)")
    return values


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--layers", type=int, default=2)
    args = parser.parse_args()

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    fig, axes = plt.subplots(1, 2, figsize=(11, 5))

    g_ring = ring(16)
    state_ring = NetworkState(g_ring)
    state_ring.entangle_along_edges(np.random.default_rng(args.seed), layers=args.layers)
    kmap_ring = curvature_map(state_ring, r=1)
    layout_ring = nx.circular_layout(g_ring)
    vals_ring = plot_one(axes[0], g_ring, kmap_ring, layout_ring, "16-node ring")

    g_sq = square_lattice(4, 4)
    state_sq = NetworkState(g_sq)
    state_sq.entangle_along_edges(np.random.default_rng(args.seed), layers=args.layers)
    kmap_sq = curvature_map(state_sq, r=1)
    layout_sq = nx.spring_layout(g_sq, seed=args.seed)
    vals_sq = plot_one(axes[1], g_sq, kmap_sq, layout_sq, "4x4 square lattice")

    fig.suptitle(f"Entropic curvature maps ($r=1$, {args.layers} entangling layers, seed={args.seed})")
    fig.tight_layout()
    out = FIGURES_DIR / "curvature_maps_v2.png"
    fig.savefig(out, dpi=150)
    print(f"saved {out}")

    for name, vals in [("ring", vals_ring), ("square", vals_sq)]:
        v = np.array(vals)
        print(f"{name}: min={v.min():.3f} max={v.max():.3f} mean={v.mean():.3f} std={v.std():.3f} bits (n={len(v)} nodes)")

    # degree correlation for the square lattice (referenced in the paper text)
    degrees = [g_sq.degree(v) for v in g_sq.nodes() if v in kmap_sq]
    kvals = [kmap_sq[v] for v in g_sq.nodes() if v in kmap_sq]
    corr = np.corrcoef(degrees, kvals)[0, 1]
    print(f"square lattice: Pearson corr(K_v, degree) = {corr:.3f}")


if __name__ == "__main__":
    main()
