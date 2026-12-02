# VR22 veto comparison and plot legends

27 November 2026. See the [pipeline restructure checkpoint](2026-11-27-pipeline-restructure.md) for the decode and fit stages.

## vr22-07 results

Both passes used the same decoded input and flagged five 5 ms spark windows. Each workflow run produced an uncut fit and a fit after spark removal.

| Setting | Exposure removed | Usable exposure |
|---|---:|---:|
| `--veto off` (flagged 5 ms windows only) | 0.025 s | 189.9626 s |
| `--veto 1,20` (1 s before and 20 s after each flagged window, merging overlaps) | 42.23 s | 147.7576 s |

The Hammer batch folder is `~/warTPC/results/vr22-07_spark-veto-comparison_2026-11-27/`. The two settings are in `5ms-only/` and `5ms-plus-veto-1s-before-20s-after/`.

The downloaded plots are in `~/Desktop/veto-off/` and `~/Desktop/veto-1-20/` on the Mac. All 42 PNGs in each folder were updated locally and checked for the boxed legend. This includes the X/Y projections, combined integral plots, spark diagnostics, and dataset summaries.

## Plot changes

- Per-run X/Y mean and positional RMS histograms now scale their x-axis to their bins. The old 0–256 pixel axis made tightly clustered values difficult to see. All four post-cut histograms were regenerated from the `vr22-07` CSV and checked for visible bars.
- The final workflow labels every exported PNG with a boxed legend. The two comparison modes show `5 ms spark windows | Veto off` and `5 ms spark windows | Veto (-1, +20) s`.
- The local checkout contains the legend change in commit `e0ec3b8`. The Hammer checkout and an end-to-end Hammer run with that change still need verification.

## Repeat for vr22-01

From the updated checkout on Hammer, inside a compute allocation:

```bash
cd ~/warTPC/warTPC_pipeline
dataset="$HOME/warTPC/decoded_data/voltage-run-22-11-2026"
bash scripts/workflow.sh -i "$dataset" -o ~/warTPC/results/vr22-01/veto-off --runs vr22-01 --veto off
bash scripts/workflow.sh -i "$dataset" -o ~/warTPC/results/vr22-01/veto-1-20 --runs vr22-01 --veto 1,20
```

For a first run into these output folders, copy the plots from a Mac terminal:

```bash
scp -r phrvbh@hammer.scrtp.warwick.ac.uk:warTPC/results/vr22-01/veto-off/voltage-run-22-11-2026_results/plots ~/Desktop/vr22-01-veto-off
scp -r phrvbh@hammer.scrtp.warwick.ac.uk:warTPC/results/vr22-01/veto-1-20/voltage-run-22-11-2026_results/plots ~/Desktop/vr22-01-veto-1-20
```

For a repeat run, use the results directory printed by the workflow, which may have a numeric suffix. The `vr22-01` runs and downloads have yet to be verified.
