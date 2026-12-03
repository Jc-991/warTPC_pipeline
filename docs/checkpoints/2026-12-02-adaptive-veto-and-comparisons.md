# Adaptive veto, combined comparisons, and 5 RMS follow-up

2 December 2026. Follows the [VR22 veto comparison checkpoint](2026-11-27-veto-comparison.md).

## Spark workflow

- Omitting `--sparks` runs one spark-cut fit. `--sparks on` runs the uncut and spark-cut fits with paired plots, and `--sparks off` runs one uncut fit.
- The default veto pads each flagged 5 ms bin by 1 s before and `U = min(20 s, T / (2N))` after, where `T` is the original run exposure and `N` is the total flagged-bin count for that run. Padding applies after detection. Overlaps merge and excluded exposure counts only time inside the recording. With zero flagged bins there is no veto.
- The former 50% hit-count fallback was removed in `6c25a2d`. A cut that leaves zero hits or zero usable exposure is still rejected. The old fallback affected `vr22-07`, `vr22-08`, and `vr22-10` through `vr22-13`. Those six runs were rerun on Hammer under `~/warTPC/results/vr22-adaptive-rerun/`.
- Per-run legends read the applied padding from `spark_status.txt`, using a standard minus sign. For example, the adaptive runs gave `(-1 s, +14.9996 s)` for `vr22-01` and `(-1 s, +20 s)` for `vr22-06`.

## Production and comparisons

- Hammer results are under `~/warTPC/results/all-adaptive/`. The comparison combines voltage runs from 18, 19, 20, and 22 November and pressure passes 01–05. Its source table records 79 run rows across the nine datasets.
- Pressure data were decoded from `~/warTPC/data/pressure-pass-*` into `~/warTPC/decoded_data/` before fitting. The earlier copy of pressure pass 01 in `decoded_data` contained raw TPX3 files.
- Local exports are under `~/Desktop/voltage-runs-adaptive/` and `~/Desktop/pressure-passes-adaptive/`. The current combined export is `~/Desktop/comparison/`. The local Pass 05 export now has its original `plots/results.csv`, which was used for the latest regeneration.
- The comparison legends use `voltage-Nov_18`, `voltage-Nov_19`, `voltage-Nov_20`, `voltage-Nov_22`, and `pressure-pass-01` through `pressure-pass-05`. Run `scripts/compare-optical-results.sh` with one `--series LABEL PATH` per dataset and a new or empty output folder.
- Physics comparisons put all series on shared axes, one figure per quantity and scale. The top-level comparison overlays and physics plots share the same large-error-bar rule. Affected points keep their measured coordinates as a cross in the series colour. The regenerated `notes.csv` records 9 hidden error bars in top-level comparisons and 11 in physics plots. The plotting changes were verified with the nine downloaded datasets.

## Single-pass 5 RMS test

`WARTPC_SPARK_CUT_RMS=5` overrides the default 10 RMS threshold for a single command. The test applied one grouped detection pass and the adaptive veto to three Pass 05 runs. Hammer output is under `~/warTPC/results/pressure-pass-05-5rms/` and the local export is under `~/Desktop/pressure-pass-05-5rms/`.

| Run | Flagged bins at 10 RMS | Flagged bins at 5 RMS | Applied U at 5 RMS | Exposure excluded at 5 RMS |
|---|---:|---:|---:|---:|
| `prp5-18` | 1 | 8 | 3.74988 s | 21.80775 s |
| `prp5-19` | 2 | 3 | 9.99971 s | 22.71441 s |
| `prp5-20` | 1 | 1 | 20 s | 21.005 s |

The run IDs use `prp5-18`, `prp5-19`, and `prp5-20`.

## Iterative 5 RMS test

On `prp5-18`, iterative detection recalculated the mean and RMS of summed ToT after removing the bins flagged in each pass. It flagged 8, 2, and 0 new bins in three passes. The adaptive veto was applied once to the 10 unique flagged bins and excluded 27.357537 s, compared with 21.80775 s for the single-pass baseline. `spark_status.txt` records the per-pass counts. `--spark-iterative on|off` selects the workflow mode and defaults to off.

## Revised spark cut and adaptive veto

- The grouped cut flags a 5 ms bin when its summed ToT exceeds either mean + 5 RMS or a fixed threshold. The fixed threshold was lowered from 2.7 ms to 1 ms of cumulative ToT per 5 ms bin (from 2,700,000 ns to 1,000,000 ns). Production reruns used one detection pass.
- The revised adaptive veto pads each flagged bin by `D = min(1 s, U)` before its start and `U = min(20 s, T / (2N))` after its end. `T` is the original exposure and `N` is the number of flagged bins before padding and merging.
- At the 2.7 ms cutoff on `prp5-18`, both padding rules started from the same 1,531 flagged bins. Changing the padding increased usable exposure from 3.51 ms to 17.68 s, and the X sideband fit completed on the rerun.
- At the 1 ms cutoff with `--veto off`, `prp5-18` flagged 5,344 bins and retained 33.28 s. The grouped cut removed the flagged bins without padding.
- After testing adaptive padding at the 1 ms cutoff on `prp5-17` and `prp5-18`, all five pressure passes were rerun with the same settings. The Hammer results are under `~/warTPC/results/production/all-pressure-passes-5rms-or-1m-adaptive/` and the local export is under `~/Desktop/prp_new_cut_021226/`.

## Diagnostic plots and next check

- Plot 130 shows only the hits retained after spark removal, on the same time and ToT bins as plot 060. Plot 140 shows the same grouped ToT histogram as plot 050 with a linear y-axis. The per-run export also includes `run_summary_readable.txt`.
- The plotting script now places plot 050’s statistics box above the middle legend. The 33 existing plot 050 PNGs in the local production export still use the upper-left box and would need regeneration from the decoded data.
- Compare the number of flagged bins, usable exposure, and X/Y sideband fit stability across pressure passes 01–05 before settling on the cutoff.
