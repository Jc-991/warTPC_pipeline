#!/usr/bin/env python3
"""Compare the ToT-weighted X position of hits retained after the spark veto."""

import argparse
import csv
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
from matplotlib import pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blackbox"))
from optical_summary import read_optical_values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", "--output", type=Path, required=True)
    parser.add_argument("runs", type=Path, nargs="+", help="Completed optical run folders")
    args = parser.parse_args()
    rows = []
    for run in args.runs:
        tot_map = np.load(run / "diagnostics" / "perChipTOT.npy")
        weights = tot_map.sum(axis=0, dtype=float)
        if weights.sum() <= 0:
            parser.error(f"{run}: no retained ToT")
        x = np.arange(weights.size)
        mean = np.average(x, weights=weights)
        rms = np.sqrt(np.average((x - mean) ** 2, weights=weights))
        vp = read_optical_values(run, run.name).get("v_over_p")
        rows.append((run.name, vp, mean, rms))

    args.output.mkdir(parents=True, exist_ok=True)
    with (args.output / "retained_x.csv").open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(("run", "v_over_p", "mean_x_pixel", "x_rms_pixel"))
        writer.writerows(rows)

    for mode, xlabel in (("run", "Run"), ("v_over_p", "V/P (kV/bar)")):
        fig, ax = plt.subplots(figsize=(10, 5), layout="constrained")
        if mode == "run":
            names, _, means, rms = zip(*rows)
            x_values = range(len(rows))
            ax.set_xticks(list(x_values), names, rotation=45, ha="right")
        else:
            available = [(vp, mean, rms) for _, vp, mean, rms in rows if vp is not None]
            if not available:
                plt.close(fig)
                continue
            x_values, means, rms = zip(*available)
        ax.errorbar(x_values, means, yerr=rms, fmt="o", capsize=3)
        ax.set(
            xlabel=xlabel,
            ylabel="ToT-weighted X position (pixels)",
            title="X position after spark removal (bars show positional RMS)",
        )
        ax.grid(alpha=.25)
        fig.savefig(args.output / f"retained_x_by_{mode}.png", dpi=150)
        plt.close(fig)


if __name__ == "__main__":
    main()
