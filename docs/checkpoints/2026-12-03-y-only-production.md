# Y-only optical production and pressure-run recovery

3 December 2026. Follows the [2 December adaptive-veto checkpoint](2026-12-02-adaptive-veto-and-comparisons.md).

## Production analysis settings

- Grouped spark detection uses one pass over occupied 5 ms bins. A bin is flagged when its summed ToT exceeds mean + 10 RMS. The experimental fixed 1,000,000-unit cutoff was disabled after it removed part of the high-energy signal. Iterative detection defaults to off.
- Each flagged bin is vetoed from its start minus 1 s to its end plus `U = min(20 s, T / (2N))`, where `T` is the original run exposure and `N` is the number of flagged bins before merging. Overlapping windows merge. If no bins are flagged, no veto is applied.
- Production estimates `S_O` and `B_O` from 30 Y-sideband fits per run (10 window settings × 3 polynomial degrees). The preceding analysis used 60 X and Y fits. High-ToT X projections in `prp5-18`–`prp5-20` were identified as a concern. The X position from the retained ToT map is a separate diagnostic.
- Plot 010 uses a lower-left origin with both pixel axes fixed to 0–256. For the Pass 05 export, plots 040 and 110 are the log and linear grouped-ToT histograms. Their statistics box and legend share a right edge. Plot IDs can shift when the exported set changes.

## Production batches and recovered runs

- Hammer voltage batch is `~/warTPC/results/all-voltage-y-only-10rms-20261203-112329/`, covering 18, 19, 20 and 22 November. Pressure batch is `~/warTPC/results/all-pressure-y-only-10rms-20261203-114008/`, covering passes 01–05. Local copies use the same names under `~/Desktop/`.
- A Pass 05 preview plotted `prp5-01` through `prp5-19` while run 20 was pending. The fresh `prp5-20` decode took 364 s and completed under `~/warTPC/decoded_data/prp5-20-redecode-20261203-130210/pressure-pass-05/`. The successful separate fit is under `~/warTPC/results/prp5-20-redecode-test/pressure-pass-05_results/`. The canonical Pass 05 results now include all 20 runs.
- `prp2-04` was recovered. The local Pass 02 export contains its fit and per-run plots, but its source `results.csv` retains the legacy `excluded=yes` flag. Plotting defaults also list `prp3-04` as excluded. Successful new results for `prp1-05`, `prp3-04`, and `prp4-04` were not confirmed in this session.
- On `vulcan3`, the slow `prp1-05` decode was observed under a user-slice `memory.high` of 5,623,508,992 bytes (5.24 GiB). The counter continued rising while decoder threads accumulated CPU time, and no OOM kill was recorded. Free node RAM and output disk space were available. If retrying, use one decoder at a time and a scheduled job with a higher effective memory allowance if available.
- `decode.sh` starts a fresh `tpx3dump` process per selected run and defaults to a 10-minute timer per run. `--timeout 0` with `WARTPC_DECODE_TIMEOUT_S=0` disables that timer. After a successful decode, the partial HDF5 is renamed to `output.hdf5`. That file holds decoded hits before spark removal. The fit applies the cut in memory and exports summaries, plots, and retained ToT maps.

## Comparisons and slides

- `~/Desktop/comparison_vol_pre_01/` is the refreshed local comparison. It uses nine datasets and 80 run rows, including `prp5-20` and `prp2-04`. The old exclusion for `prp2-04` was cleared only in a temporary input for the comparison. The Pass 02 source CSV was left intact.
- Comparison plots now offer linear and log y scales for `S_O`, `B_O`, and `S_O/B_O`. The current-cut Mean X plots are `physics/S06_X_mean_physics_linear.png` and `streaming/S05_X_mean_streaming_linear.png`. They use ToT-weighted X positions from the retained maps for all 80 runs, with spatial RMS bars. They match the Mean Y comparison style. They are distinct from the older background-subtracted X-sideband plots.
- The user-edited deck is `../slides/jyan_20261203warTPC_raw_data_summary_v2.pptx`. A separate copy, `jyan_20261203warTPC_raw_data_summary_v2_changes.pptx`, adds “What changed in this analysis” after the cover. The supervisor asked for the reason for using Y only and the exact adaptive veto formula. The old Mean X slide used historical plots. Use the fresh retained-ToT Mean X figures if updating it.

## Pending X-sideband diagnostic

- Local retained maps were sufficient to plot post-cut X ToT profiles for `prp5-17`–`prp5-20`. Exact background-subtracted plots require running the original optical analysis on the decoded HDF5 inputs.
- The standard workflow now accepts `WARTPC_X_PROJECTION=1` to add one X fit at the standard `4to8` quadratic setting per run. It is off by default. Run the four selected Pass 05 runs in a separate diagnostic results folder with 10 RMS and adaptive padding. Verify the exported `*x_projection_signal.png` files before using them in the deck. The additional X variation can affect the diagnostic background summary, so keep those outputs out of the Y-only comparison.
