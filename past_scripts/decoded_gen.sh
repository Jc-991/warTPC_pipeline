#!/usr/bin/env bash
# Stage arbitrary TPX3 paths for the standard decoder.
set -uo pipefail
source "$(dirname -- "$0")/../scripts/stages/common.sh"

usage() {
  cat <<'HELP'
Usage: bash past_scripts/decoded_gen.sh -i RAW_DIRECTORY -o DECODED_ROOT
                                      [--kind pressure|voltage|methane] [--dry-run]

Writes DECODED_ROOT/<category>/optical/<run>/output.hdf5, with settings.csv
when available, logs/decode/, decode_status.txt and a decode_manifest.tsv.
Uses one run ID per TPX3 file in sorted path order, including individual
frames of multi-frame acquisitions. Reuses HDF5 files from the earlier
mirrored layout when available. The decoder has no per-file timer.
HELP
}

input_root= output_root= kind= dry_run=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    -i|--input) [[ $# -ge 2 ]] || die "$1 needs a directory"; input_root=$2; shift 2 ;;
    -o|--output) [[ $# -ge 2 ]] || die "$1 needs a directory"; output_root=$2; shift 2 ;;
    --kind) [[ $# -ge 2 ]] || die "$1 needs a category"; kind=$2; shift 2 ;;
    --dry-run) dry_run=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown argument: $1" ;;
  esac
done

[[ -n "$input_root" && -n "$output_root" ]] || { usage >&2; exit 2; }
input_root=$(cd -- "$input_root" && pwd -P) || die "cannot open input directory"
kind=${kind:-${input_root##*/}}
case "$kind" in
  pressure) prefix=pr ;;
  voltage) prefix=vr ;;
  methane) prefix=mr ;;
  *) die "use --kind pressure, voltage, or methane" ;;
esac

scratch=$(mktemp -d "${TMPDIR:-/tmp}/wartpc-decode.XXXXXX") || die "cannot create temporary directory"
trap 'rm -rf -- "$scratch"' EXIT
find "$input_root" -type f -iname '*.tpx3' -print0 |
  LC_ALL=C sort -z > "$scratch/inputs" || die "cannot list TPX3 files"
target="$output_root/$kind"
manifest="$scratch/decode_manifest.tsv"
printf 'run_id\tinput_path\tframe_mode\n' > "$manifest"
count=0
previous_parent=
shopt -s nullglob nocaseglob
while IFS= read -r -d '' input; do
  relative=${input#"$input_root"/}
  [[ "$relative" != *$'\t'* && "$relative" != *$'\n'* ]] || die "tabs and newlines are unsupported in input paths"
  parent=${input%/*}
  if [[ "$parent" != "$previous_parent" ]]; then
    frames=("$parent/"*.tpx3)
    frame_mode=single
    (( ${#frames[@]} <= 1 )) || frame_mode=independent
    previous_parent=$parent
  fi
  count=$((count + 1))
  printf '%s-%02d\t%s\t%s\n' "$prefix" "$count" "$relative" "$frame_mode" >> "$manifest"
done < "$scratch/inputs"
(( count > 0 )) || die "no .tpx3 files found under $input_root"
if (( dry_run )); then
  printf '%s: %d TPX3 files -> %s/optical/ (%s IDs)\n' "$kind" "$count" "$target" "$prefix"
  exit 0
fi

mkdir -p -- "$target" || die "cannot create $target"
if [[ -f "$target/decode_manifest.tsv" ]]; then
  cmp -s "$manifest" "$target/decode_manifest.tsv" ||
    die "input list differs from $target/decode_manifest.tsv; use a new output root to preserve run IDs"
else
  [[ ! -e "$target/optical" ]] || die "$target/optical already exists without a decode manifest"
  mv -- "$manifest" "$target/decode_manifest.tsv" || die "cannot save decode manifest"
fi

{
  read -r header
  while IFS=$'\t' read -r run relative frame_mode; do
    input="$input_root/$relative"
    parent=${input%/*}
    stage="$scratch/$kind/optical/$run"
    mkdir -p -- "$stage" && ln -s -- "$input" "$stage/rawdata_000000.tpx3" ||
      die "cannot stage $input"
    settings="$parent/settings.csv"
    if [[ ! -s "$settings" && "${parent##*/}" == raw ]]; then
      settings="${parent%/*}/settings.csv"
    fi
    if [[ -s "$settings" ]]; then
      ln -s -- "$settings" "$stage/settings.csv" || die "cannot stage $settings"
    fi

    # Backfill the organised layout without decoding an existing frame again.
    legacy="$target/${relative%.*}.hdf5"
    output="$target/optical/$run/output.hdf5"
    if [[ -s "$legacy" && ! -s "$output" ]]; then
      mkdir -p -- "${output%/*}" "$target/logs/decode" || die "cannot create directories for $run"
      ln -f -- "$legacy" "$output" || die "cannot reuse $legacy"
      printf 'Reused decoded frame: %s\n' "$legacy" > "$target/logs/decode/$run.log"
    fi
  done
} < "$target/decode_manifest.tsv"

WARTPC_DECODE_TIMEOUT_S=0 bash "$REPO/scripts/stages/decode.sh" \
  -i "$scratch/$kind" -o "$output_root" --timeout 0
