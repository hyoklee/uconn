#!/bin/bash
# usage: stage.sh <dir with the browser downloads>
# The repository's file links answer automated clients with a Cloudflare
# browser check, so a person downloads the files from
# https://digitalcommons.lib.uconn.edu/reil_datasets/7/ :
#   Dataset.zip (423,017 kB), the main PDF (799 KB) and LICENSE.txt.
# This unpacks Dataset.zip into $UCONN_SCRATCH/ref, records SHA-256 sums, and
# writes the OMNI file and the HDF5 inventory. The PDF goes to doc/uconn.pdf.
set -e
src=$(cd "$1" && pwd)
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
source "$here/clio_env.sh"
ref=$UCONN_SCRATCH/ref
[ -f "$src/Dataset.zip" ] || { echo "no Dataset.zip in $src" >&2; exit 1; }
[ -e "$ref" ] && { echo "$ref exists: move it away first" >&2; exit 1; }
mkdir -p "$ref" "$here/results"
"$UCONN_PY" -I -m zipfile -e "$src/Dataset.zip" "$ref"
n=$(find "$src" -maxdepth 1 -name '*.pdf' | wc -l)
if [ "$n" = 1 ]; then
  find "$src" -maxdepth 1 -name '*.pdf' -exec cp {} "$repo/doc/uconn.pdf" \;
else
  echo "WARNING: $n PDFs in $src, expected 1: copy the paper to doc/uconn.pdf yourself" >&2
fi
(cd "$src" && find . -maxdepth 1 -type f \( -name 'Dataset.zip' -o -name '*.pdf' -o -name 'LICENSE.txt' \) -exec sha256sum {} +) > "$here/results/sha256.txt"
"$UCONN_PY" -I "$repo/omni/make_omni.py" "$ref" > "$repo/omni/uconn_field_machines.omni.yaml"
"$UCONN_PY" -I "$repo/src/ref/h5_inventory.py" "$ref" > "$here/results/inventory.json"
echo "staged in $ref"
