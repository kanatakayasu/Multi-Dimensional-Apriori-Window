#!/usr/bin/env python3
"""EX-1 結果（合成データ Shape A/B/C/D）をヒートマップ化する。"""

import argparse
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT = ROOT / 'experiments/figures/generated/ex1'
PAPER_FIGS = [ROOT / 'paper/1_DSAA2026' / lang / 'fig' for lang in ('jpn', 'eng')]

# --- EX-1 データ (3-seed average, p_embed=0.25) ---
shapes = ["Shape A", "Shape B", "Shape C", "Shape D"]

# EX-1-1: F1 (Ours, Colocation, STCP-Miner)
f1_methods = ["Ours†", "Colocation", "STCP-Miner"]
f1_data = np.array([
    [1.000, 0.876, 0.917],
    [1.000, 0.825, 0.895],
    [1.000, 0.816, 0.850],
    [1.000, 0.356, 0.601],
])

# EX-1-2: mean Jaccard (Ours, LISA, MZoom, ST-DBSCAN)
mj_methods = ["Ours†", "LISA", "MZoom", "ST-DBSCAN"]
mj_data = np.array([
    [1.000, 0.150, 0.029, 0.190],
    [1.000, 0.157, 0.028, 0.188],
    [1.000, 0.145, 0.026, 0.174],
    [1.000, 0.098, 0.020, 0.190],
])

def generate(output=DEFAULT_OUTPUT, *, paper_dirs=()):
    """Render the archived three-seed averages; publish only when requested."""
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        "font.family": "serif",
        "mathtext.fontset": "cm",
        "font.size": 8,
        "axes.labelsize": 9,
        "axes.titlesize": 9,
        "axes.linewidth": 0.6,
    })

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.0, 2.6),
                                     gridspec_kw={"width_ratios": [3, 4]})

    # --- (a) F1 ヒートマップ ---
    vmax_f1 = 1.0
    im1 = ax1.imshow(f1_data, aspect="auto", cmap="Blues",
                      vmin=0, vmax=vmax_f1)
    for i in range(len(shapes)):
        for j in range(len(f1_methods)):
            val = f1_data[i, j]
            color = "white" if val > vmax_f1 * 0.55 else "black"
            ax1.text(j, i, f"{val:.3f}", ha="center", va="center",
                     fontsize=8, fontweight="bold", color=color)

    ax1.set_xticks(range(len(f1_methods)))
    ax1.set_xticklabels(f1_methods, fontsize=7.5, rotation=35, ha="right")
    ax1.set_yticks(range(len(shapes)))
    ax1.set_yticklabels(shapes, fontsize=7.5)
    ax1.set_title("(a) Pattern Detection (F1)", pad=6)
    cbar1 = fig.colorbar(im1, ax=ax1, shrink=0.85, pad=0.03)
    cbar1.ax.tick_params(labelsize=6.5)

    # --- (b) mean Jaccard ヒートマップ ---
    vmax_mj = 0.25
    im2 = ax2.imshow(mj_data, aspect="auto", cmap="Blues",
                      vmin=0, vmax=vmax_mj)
    for i in range(len(shapes)):
        for j in range(len(mj_methods)):
            val = mj_data[i, j]
            color = "white" if val > vmax_mj * 0.55 else "black"
            ax2.text(j, i, f"{val:.3f}", ha="center", va="center",
                     fontsize=8, fontweight="bold", color=color)

    ax2.set_xticks(range(len(mj_methods)))
    ax2.set_xticklabels(mj_methods, fontsize=7.5, rotation=35, ha="right")
    ax2.set_yticks(range(len(shapes)))
    ax2.set_yticklabels(shapes, fontsize=7.5)
    ax2.set_title("(b) Region Recovery (mean Jaccard)", pad=6)
    cbar2 = fig.colorbar(im2, ax=ax2, shrink=0.85, pad=0.03)
    cbar2.ax.tick_params(labelsize=6.5)

    fig.tight_layout(w_pad=2.0)

    for ext in ("pdf", "png"):
        path = output / f"fig_ex1_heatmap.{ext}"
        fig.savefig(path, bbox_inches="tight", dpi=300)
        for dest in paper_dirs:
            dest.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, dest / path.name)
    plt.close(fig)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument('--publish', action='store_true', help='Copy to both DSAA manuscript figure directories')
    args = parser.parse_args()
    print(generate(args.output_dir, paper_dirs=PAPER_FIGS if args.publish else ()))


if __name__ == '__main__':
    main()
