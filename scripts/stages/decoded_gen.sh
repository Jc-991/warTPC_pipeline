#!/usr/bin/env bash
# Decode each TPX3 file independently and mirror its path under the output root.
set -uo pipefail
source "$(dirname -- "$0")/common.sh"

usage() {
  cat <<'EOF'
Usage: bash scripts/stages/decoded_gen.sh -i RAW_DIRECTORY -o DECODED_DIRECTORY [--dry-run]

Finds .tpx3 files recursively in an extracted directory. Each file produces
one .hdf5 and one .log beside it in the mirrored output tree. Existing nonempty
HDF5 files are skipped. There is no per-file timer. Use --dry-run to list the
input and output paths without running the decoder or creating directories.
EOF
}

input_root= output_root= dry_run=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    -i|--input) [[ $# -ge 2 ]] || die "$1 needs a directory"; input_root=$2; shift 2 ;;
    -o|--output) [[ $# -ge 2 ]] || die "$1 needs a directory"; output_root=$2; shift 2 ;;
    --dry-run) dry_run=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown argument: $1" ;;
  esac
done

[[ -n "$input_root" && -n "$output_root" ]] || { usage >&2; exit 2; }
input_root=$(cd -- "$input_root" && pwd -P) || die "cannot open input directory"
if (( ! dry_run )); then
  [[ -x "$BLACKBOX/tpx3dump" ]] || die "$BLACKBOX/tpx3dump not found or not executable"
  load_environment
fi

find "$input_root" -type f -iname '*.tpx3' -print0 |
(
  decoded=0 skipped=0 failed=0 planned=0
  while IFS= read -r -d '' input; do
    relative=${input#"${input_root%/}"/}
    output="$output_root/${relative%.*}.hdf5"
    log="${output%.hdf5}.log"

    if (( dry_run )); then
      printf '%s -> %s\n' "$input" "$output"
      planned=$((planned + 1))
      continue
    fi
    if [[ -s "$output" ]]; then
      printf 'Skipping %s (already decoded)\n' "$relative"
      skipped=$((skipped + 1))
      continue
    fi

    output_dir=$(dirname -- "$output")
    mkdir -p -- "$output_dir" || die "cannot create $output_dir"
    scratch=$(mktemp -d "$output_dir/.decode.XXXXXX") || die "cannot create temporary directory in $output_dir"
    printf 'Decoding %s\n' "$relative"
    if "$BLACKBOX/tpx3dump" -i "$input" -o "$scratch/output.hdf5" >"$log" 2>&1 &&
       [[ -s "$scratch/output.hdf5" ]] && mv -f -- "$scratch/output.hdf5" "$output"; then
      decoded=$((decoded + 1))
    else
      printf 'Failed: %s (see %s)\n' "$relative" "$log" >&2
      failed=$((failed + 1))
    fi
    rm -f -- "$scratch/output.hdf5"
    rmdir -- "$scratch" || die "cannot remove temporary directory $scratch"
  done

  (( decoded + skipped + failed + planned > 0 )) || die "no .tpx3 files found under $input_root"
  if (( dry_run )); then
    printf '%d files found\n' "$planned"
  else
    printf '%d decoded, %d skipped, %d failed\n' "$decoded" "$skipped" "$failed"
  fi
  (( failed == 0 ))
)
