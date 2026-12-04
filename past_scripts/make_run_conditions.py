"""Build a run-conditions table (CSV + PNG) from the run folder names of one dataset.

Usage:
  python3 make_run_conditions.py DATASET_DIR [--title "Pressure scan"] [--prefix prs]
                                 [--sort pressure|v4|ch4|time] [--out OUT_DIR] [--settings]
--settings also writes settings.csv into every run folder, in the pipeline's format:
  ID,P,V0,V1,V2,V3,V4,CH4 %,start time   (one line, no header; CH4 0 when the name has none)

Folder name format, e.g.
  data_1206mbar_1s_09fps_FC-5k_GEMs_-1350_-100_0_1450_dec_10_2025[_ch4-0.5]
  pressure | acq. setting (ignored) | cathode kV | THGEM E1 E2 E3 E4 (V) | date | [CH4 %]
Exposure is read from measurement_metadata.json (NumberOfFrames x ExposureTime);
it is the nominal acquisition time, not the fitted Blackbox optical exposure.
"""
import argparse
import csv
import json
import re
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ap = argparse.ArgumentParser()
ap.add_argument("dataset", type=Path)
ap.add_argument("--title", default=None)
ap.add_argument("--prefix", default=None, help="run ID prefix, e.g. prs -> prs-01")
ap.add_argument("--sort", default="time", choices=["pressure", "v4", "ch4", "time"])
ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
ap.add_argument("--settings", action="store_true",
                help="also write settings.csv (pipeline format) into each run folder")
ap.add_argument("--csv", action="store_true", help="also write a combined table CSV next to the PNG")
args = ap.parse_args()

src = args.dataset.resolve()
name = src.name
title = args.title or f"{name.capitalize()} scan"
prefix = args.prefix or name[:3].lower()

PAT = re.compile(
    r"data_(?P<p>\d+)mbar_.*?_FC(?P<fc>-?\d+(?:\.\d+)?)k_GEMs_"
    r"(?P<v1>-?\d+)_(?P<v2>-?\d+)_(?P<v3>-?\d+)_(?P<v4>-?\d+)_"
    r"(?P<mon>[a-z]{3})_(?P<day>\d{1,2})_(?P<yr>\d{4})"
    r"(?:_ch4[-_](?P<ch4>\d+(?:\.\d+)?)%?)?$",
    re.I,
)
# looser pattern for the name saved in the metadata (may lack the pressure or carry a suffix)
REC = re.compile(PAT.pattern.replace(r"(?P<p>\d+)", r"(?P<p>\d*)").rstrip("$"), re.I)


def g(v):
    return f"{v:.5g}"


rows = []
for d in sorted(p for p in src.iterdir() if p.is_dir() and p.name.startswith("data_")):
    m = PAT.match(d.name)
    if not m:
        print("skipped (name not recognised):", d.name)
        continue
    notes = []
    p = int(m["p"])
    v0 = round(float(m["fc"]) * 1000)
    v1, v2, v3, v4 = (int(m[k]) for k in ("v1", "v2", "v3", "v4"))
    date = datetime.strptime(f"{m['mon']} {m['day']} {m['yr']}", "%b %d %Y").date()
    ch4 = float(m["ch4"]) if m["ch4"] else None
    exposure, start = None, ""
    meta = d / "measurement_metadata.json"
    if meta.exists():
        j = json.loads(meta.read_text())
        try:
            exposure = j["NumberOfFrames"] * j["Detector"]["Config"]["ExposureTime"]
        except (KeyError, TypeError):
            notes.append("missing: exposure_time")
        start = j.get("StartDateTime", "")
        recorded = Path(j.get("MeasurementFolder", "")).name
        if recorded and recorded != d.name:
            rm = REC.match(recorded)
            if rm:
                label = {"p": "P", "ch4": "CH4"}
                diffs = [f"{label.get(k, k.upper())} {rm[k] or 'blank'}"
                         for k in ("p", "v1", "v2", "v3", "v4", "ch4") if rm[k] != m[k]]
                tail = recorded[rm.end():].strip("_")
                if tail:
                    diffs.append(f"suffix '{tail}'")
                notes.append("renamed; recorded " + (", ".join(diffs) if diffs else "name differs"))
            else:
                notes.append(f"renamed; recorded as '{recorded[-20:]}'")
        sdate = start[:10]
        if sdate and sdate != date.isoformat():
            notes.append(f"started {sdate}")
    else:
        notes.append("missing: metadata")
    if not any((d / "raw").glob("*.tpx3")):
        notes.append("missing: raw tpx3")
    comment = (d / "comment.txt").read_text().strip() if (d / "comment.txt").exists() else ""
    if comment:
        notes.append(comment.replace("\n", " ")[:40])
    vop = (v4 - v3 + v2 - v1) / p  # V/mbar == kV/bar
    rows.append(dict(folder=d, ch4=ch4, start=start or date.isoformat(), v0=v0, v1=v1, v2=v2, v3=v3, v4=v4,
                     p=p, date=date.strftime("%d %b %Y"), exposure=exposure, vop=vop,
                     notes="; ".join(notes)))

key = {"pressure": lambda r: (r["p"], r["start"]),
       "v4": lambda r: (r["v4"], r["start"]),
       "ch4": lambda r: (r["ch4"] if r["ch4"] is not None else -1, r["start"]),
       "time": lambda r: r["start"]}[args.sort]
rows.sort(key=key)
for i, r in enumerate(rows, 1):
    r["run"] = f"{prefix}-{i:02d}"

has_ch4 = any(r["ch4"] is not None for r in rows)
header = ["Run", "V0 (V)", "V1 (V)", "V2 (V)", "V3 (V)", "V4 (V)", "Pressure\n(mbar)"]
widths = [0.7, 0.62, 0.62, 0.62, 0.62, 0.62, 1.05]
if has_ch4:
    header.append("CH4\nfraction (%)")
    widths.append(1.0)
header += ["Date", "Exposure (s)", "V43+21/P\n(kV/bar)", "Notes"]
widths += [0.95, 0.95, 0.85, 2.8]

table = []
for r in rows:
    row = [r["run"], r["v0"], r["v1"], r["v2"], r["v3"], r["v4"], r["p"]]
    if has_ch4:
        row.append("n/a" if r["ch4"] is None else g(r["ch4"]))
    row += [r["date"], "n/a" if r["exposure"] is None else g(r["exposure"]), g(r["vop"]), r["notes"]]
    table.append(row)

args.out.mkdir(parents=True, exist_ok=True)
stem = f"{name}_run_conditions"
if args.csv:
    with open(args.out / f"{stem}.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow([h.replace("\n", " ") for h in header])
        w.writerows(table)

# ---- per-run settings.csv in the warTPC pipeline format (no header):
# ID, P (mbar), V0, V1, V2, V3, V4, methane fraction (%), start time
if args.settings:
    for r in rows:
        when = r["start"][:19].replace("T", " ")
        line = [r["run"], f"{float(r['p']):.1f}", r["v0"], r["v1"], r["v2"], r["v3"], r["v4"],
                g(r["ch4"] or 0), when]
        with open(r["folder"] / "settings.csv", "w", newline="") as fh:
            csv.writer(fh).writerow(line)
    print(f"wrote settings.csv into {len(rows)} run folders")

# ---- PNG in the same style as the pressure-pass table ----
NAVY, ZEBRA, EXPO, TEXT, SUB = "#1b3a57", "#eef3f8", "#dcebf3", "#1f2d3d", "#5a6b7d"
plt.rcParams["font.family"] = ["Arial", "Helvetica", "DejaVu Sans"]
row_h, head_h = 0.32, 0.42
W = sum(widths) + 0.4
H = 1.05 + head_h + row_h * len(table) + 0.4
fig = plt.figure(figsize=(W, H), dpi=150)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W)
ax.set_ylim(H, 0)
ax.axis("off")

x0 = 0.2
ax.text(x0, 0.45, f"Run conditions | {title}", fontsize=17, weight="bold", color=TEXT, va="center")
ax.text(x0, 0.8, "Settings from run folder names; exposure from acquisition metadata",
        fontsize=10.5, color=SUB, va="center")

y = 1.05
xs = [x0]
for w_ in widths:
    xs.append(xs[-1] + w_)
expo_col = header.index("Exposure (s)")
ax.add_patch(plt.Rectangle((x0, y), xs[-1] - x0, head_h, color=NAVY, lw=0))
for c, h in enumerate(header):
    ax.text((xs[c] + xs[c + 1]) / 2, y + head_h / 2, h, ha="center", va="center",
            color="white", fontsize=9.5, weight="bold", linespacing=1.1)
y += head_h
for i, row in enumerate(table):
    if i % 2 == 0:
        ax.add_patch(plt.Rectangle((x0, y), xs[-1] - x0, row_h, color=ZEBRA, lw=0))
    ax.add_patch(plt.Rectangle((xs[expo_col], y), widths[expo_col], row_h,
                               color=EXPO, alpha=1 if i % 2 == 0 else 0.6, lw=0))
    for c, v in enumerate(row):
        ax.text((xs[c] + xs[c + 1]) / 2, y + row_h / 2, str(v), ha="center", va="center",
                color=TEXT, fontsize=9.5 if c != len(row) - 1 else 8.5)
    y += row_h
ax.plot([x0, xs[-1]], [y, y], color="#9fb3c8", lw=1)
foot = ("V43+21/P = (V4 - V3 + V2 - V1) / P.  V0 = cathode, V1-V4 = THGEM electrodes E1-E4.  "
        + ("CH4 fraction from folder name.  " if has_ch4 else "")
        + "Exposure = frames x frame time (nominal, not the fitted optical exposure).  n/a means unavailable.")
ax.text(x0, y + 0.2, foot, fontsize=7.8, color=SUB, va="center")
fig.savefig(args.out / f"{stem}.png", facecolor="white")
print(f"{len(table)} runs -> {args.out / (stem + '.png')}")
