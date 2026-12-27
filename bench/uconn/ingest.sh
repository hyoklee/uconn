#!/bin/bash
# usage: ingest.sh   (after stage.sh and clio_run.sh)
# clio-cae returns once the transfers are scheduled, not done, so compare
# clio-core with the files until every HDF5 dataset is there, value for value
# (UCONN_INGEST_WAIT seconds at most, default 600).
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
source "$here/clio_env.sh"
export PYTHONPATH=$here:$PYTHONPATH CTP_LOG_LEVEL=error
ref=${UCONN_REF:-$UCONN_SCRATCH/ref}
clio-cae "${UCONN_OMNI:-$repo/omni/uconn_field_machines.omni.yaml}" > "$UCONN_SCRATCH/cae.log" 2>&1 || { tail -5 "$UCONN_SCRATCH/cae.log"; exit 1; }
end=$((SECONDS + ${UCONN_INGEST_WAIT:-600}))
until "$UCONN_PY" "$repo/src/ref/compare_cte.py" "$ref" > "$UCONN_SCRATCH/compare.json" 2> "$UCONN_SCRATCH/compare.err"; do
  [ $SECONDS -lt $end ] || { echo "ingest incomplete or different: $UCONN_SCRATCH/compare.json" >&2; exit 1; }
  sleep 2
done
cat "$UCONN_SCRATCH/compare.json"
