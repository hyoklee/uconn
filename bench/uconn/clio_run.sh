#!/bin/bash
# usage: clio_run.sh [stop]
# (Re)start the private runtime (port 9816) and wait for it, or stop it.
# Stops only the runtime this script started before (its pid file).
here=$(cd "$(dirname "$0")" && pwd)
source "$here/clio_env.sh"
mkdir -p "$UCONN_SCRATCH"
log=${UCONN_RUNTIME_LOG:-$UCONN_SCRATCH/runtime.log}
pidf=$UCONN_SCRATCH/runtime.pid
if [ -f "$pidf" ]; then
  old=$(cat "$pidf")
  # The pid may have been reused since: check that it is still a clio_run.
  if grep -qa clio_run "/proc/$old/cmdline" 2>/dev/null; then
    kill "$old"
    timeout 120 bash -c "while kill -0 $old 2>/dev/null; do sleep 0.5; done"
  fi
  rm -f "$pidf"
fi
[ "$1" = stop ] && exit 0
CTP_LOG_LEVEL=${CTP_LOG_LEVEL:-info} nohup clio_run start > "$log" 2>&1 &
pid=$!
echo "$pid" > "$pidf"
if ! timeout 120 bash -c "until grep -q 'dashboard listening' '$log'; do kill -0 $pid || exit 1; sleep 0.5; done"; then
  echo "runtime did not come up: see $log" >&2
  exit 1
fi
echo "runtime pid $pid log $log"
