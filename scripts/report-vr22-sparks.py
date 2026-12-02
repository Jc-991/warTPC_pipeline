#!/usr/bin/env python3
"""Package paired optical spark study results."""

import argparse
import csv
from pathlib import Path
import re
import shutil
import sys
from PIL import Image, ImageDraw, ImageFont, PngImagePlugin

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "blackbox"))
from optical_summary import (
    BACKGROUND_NORMALIZED_COLUMNS, CONDITION_COLUMNS, PROJECTION_COLUMNS,
    VARIATION_SUMMARY_COLUMNS, read_optical_values,
    read_projection_observables, write_text_summary,
)

RUNS = tuple(f"vr22-{number:02d}" for number in range(6, 14))
PAIRED_PLOTS = (
    "x_projection_signal.png", "y_projection_signal.png", "combined_integral_distribution.png",
)
DIAGNOSTICS = (
    "tot-vs-time-before-sparks.png",
    "tot-distribution-before-sparks.png",
    "tot-vs-time-spark-removal.png",
)
SUMMARY_COLUMNS = (
    "run", "spark_count", "spark_algorithm_iterations", "removal_applied", "exposure_before_s",
    "exposure_after_s", "exposure_excluded_s", "S_O_ms", "S_O_norm_ms_per_s",
    "S_O_norm_rms_ms_per_s", "S_O_error_in_percentage",
    "percentage_of_removed_exposure", "fraction_of_removed_exposure", "S_O_error_fraction",
    *CONDITION_COLUMNS, *PROJECTION_COLUMNS, *VARIATION_SUMMARY_COLUMNS, *BACKGROUND_NORMALIZED_COLUMNS,
    "S_O_over_B_O_ratio", "S_O_over_B_O_ratio_err", "projection_position_unit", "issues",
)
def write_csv(path, fields, rows):
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def copy_plot(source, destination, issues):
    if source.is_file():
        shutil.copy2(source, destination)
    else:
        issues.append(f"missing {destination.name}")


def label_plot(path, label):
    with Image.open(path) as source:
        previous_label = source.info.get("Spark settings")
        if source.info.get("Spark settings style") == "legend" and previous_label == label:
            return
        image = source.convert("RGB")
        dpi = source.info.get("dpi", (150, 150))
    size = max(16, round(image.width * 0.018))
    band = 3 * size
    if previous_label:
        image = image.crop((0, band, image.width, image.height))
    try:
        font = ImageFont.load_default(size=size)
    except TypeError:  # Pillow versions before scalable default fonts
        font = ImageFont.load_default()
    canvas = Image.new("RGB", (image.width, image.height + band), "white")
    draw = ImageDraw.Draw(canvas)
    left, top, right, bottom = draw.textbbox((0, 0), label, font=font)
    x = image.width - (right - left) - 3 * size
    y = (band - (bottom - top)) / 2
    padding = size / 2
    draw.rounded_rectangle(
        (x - padding, y - padding, x + right - left + padding, y + bottom - top + padding),
        radius=padding / 2, fill="#f7f7f7", outline="#777777",
    )
    draw.text((x - left, y - top), label, fill="black", font=font)
    canvas.paste(image, (0, band))
    metadata = PngImagePlugin.PngInfo()
    metadata.add_text("Spark settings", label)
    metadata.add_text("Spark settings style", "legend")
    canvas.save(path, dpi=dpi, pnginfo=metadata)


def copy_run_plots(before_plots, after_plots, diagnostics, destination, issues, spark_label):
    """Copy the ten per-run figures (available ones) with explicit before/after filenames."""
    name = "2D_integrated_ToT.png"
    copy_plot(after_plots / name, destination / name, issues)
    if (destination / name).is_file():
        label_plot(destination / name, f"After spark removal | {spark_label}")
    for name in DIAGNOSTICS:
        source = after_plots / name
        if not source.is_file():
            source = diagnostics / name
        copy_plot(source, destination / name, issues)
    for name in PAIRED_PLOTS:
        for phase, folder in (("before", before_plots), ("after", after_plots)):
            output = destination / f"{Path(name).stem}_{phase}.png"
            copy_plot(folder / name, output, issues)
            if output.is_file():
                label_plot(output, f"{phase.capitalize()} spark removal | {spark_label}")
    for phase, folder in (("before", before_plots), ("after", after_plots)):
        for source in folder.parent.glob(f"{folder.name}_*_fit_distribution.png"):
            output = destination.parent / f"{source.stem}_{phase}.png"
            shutil.copy2(source, output)
            label_plot(output, f"{phase.capitalize()} spark removal | {spark_label}")
        variations = folder / "projection_variations.csv"
        if variations.is_file():
            shutil.copy2(variations, destination / f"projection_variations_{phase}.csv")



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path, help="dataset results directory with spark removal off")
    parser.add_argument("after", type=Path, help="dataset results directory with spark removal on")
    parser.add_argument("output", type=Path, help="new report directory")
    parser.add_argument("--runs", nargs="+", default=RUNS, help="optical run folder names (default: vr22-06 through vr22-13)")
    args = parser.parse_args()
    if any(Path(run).name != run or run in (".", "..") for run in args.runs):
        parser.error("--runs requires run folder names")
    args.output.mkdir(parents=True)
    summary, windows = [], []

    for run in dict.fromkeys(args.runs):
        cleaned = args.after / "optical" / run
        plots = args.after / "plots" / "optical_per_run" / run
        destination = args.output / "optical_per_run" / run
        destination.mkdir(parents=True)
        row = {"run": run}
        issues = []
        spark_label = "Spark settings unavailable"
        summary.append(row)
        try:
            text = (cleaned / "diagnostics" / "spark_status.txt").read_text()
            report = dict(line.split(": ", 1) for line in text.splitlines() if ": " in line)
            width = report.get("Grouping width (s)")
            padding = report.get("Veto before/after each flagged window (s)")
            if width is not None:
                spark_label = f"{1000 * float(width):g} ms spark windows"
                if "Veto automatically disabled" in report:
                    spark_label += " | Veto automatically disabled"
                elif padding:
                    before_padding, after_padding = padding.split(" / ")
                    spark_label += f" | Veto ({-float(before_padding):+g}, {float(after_padding):+g}) s"
                else:
                    spark_label += " | Veto off"
            if report["Mode"] != "remove":
                issues.append("spark mode was not remove")
            count = int(report["Candidate intervals"])
            before, after = map(float, report["Exposure before/after (s)"].split(" / "))
            row.update(removal_applied=report["Removal applied"],
                       exposure_before_s=before, exposure_after_s=after,
                       exposure_excluded_s=float(report["Exposure excluded (s)"]))
            if "Time bins flagged across all passes" in report:
                row["spark_count"] = int(report["Time bins flagged across all passes"])
            elif "Time bins above ToT cut" in report:
                row["spark_count"] = int(report["Time bins above ToT cut"])
            elif "Hits above ToT cut" in report:
                row["spark_count"] = int(report["Hits above ToT cut"])
            elif report.get("Spark count rule", "").startswith("individual hits"):
                row["spark_count"] = int(report["Spark count"])
            else:
                issues.append("spark count unavailable in this report")
            if "Spark algorithm iterations" in report:
                row["spark_algorithm_iterations"] = int(report["Spark algorithm iterations"])
            elif "ToT cut (strictly greater than)" in report:
                # Earlier ToT-cut reports omitted the count but used the same single pass.
                row["spark_algorithm_iterations"] = 1
            else:
                issues.append("spark algorithm iteration count unavailable")
            if report["Removal applied"].startswith("rejected"):
                issues.append(report["Removal applied"])
            intervals = re.findall(r"^Candidate since first hit \(s\): (\S+) to (\S+)$", text, re.M)
            if len(intervals) != count:
                issues.append("candidate count differs from interval list")
            # With a veto, the excluded exposure comes from the merged veto intervals.
            vetoes = re.findall(r"^Veto since first hit \(s\): (\S+) to (\S+)$", text, re.M)
            if report["Removal applied"] == "yes":
                for index, (start, stop) in enumerate(vetoes or intervals, 1):
                    overlap = max(0, min(float(stop), before) - max(0, float(start)))
                    windows.append(dict(run=run, interval=index, start_s=start, stop_s=stop,
                                        excluded_exposure_s=f"{overlap:.9g}"))
        except (OSError, KeyError, ValueError) as error:
            issues.append(f"spark report: {error}")
        try:
            row.update(read_optical_values(cleaned, run))
            row.update(read_projection_observables(cleaned / "run_summary.txt"))
        except (OSError, ValueError, IndexError, StopIteration) as error:
            issues.append(f"optical integral unavailable: {error}")

        before_plots = args.before / "plots" / "optical_per_run" / run
        copy_run_plots(before_plots, plots, cleaned / "diagnostics", destination, issues, spark_label)
        row["issues"] = "; ".join(issues)
        write_text_summary(destination / "run_summary.txt", row)
        print(f"{run}: spark count {row.get('spark_count', 'unavailable')}"
              + (f" ({row['issues']})" if issues else ""))

    write_csv(args.output / "run_summary.csv", SUMMARY_COLUMNS, summary)
    write_csv(args.output / "excluded_intervals.csv",
              ("run", "interval", "start_s", "stop_s", "excluded_exposure_s"), windows)
    return int(any(row["issues"] for row in summary))


if __name__ == "__main__":
    raise SystemExit(main())
