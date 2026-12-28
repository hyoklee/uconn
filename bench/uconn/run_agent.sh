#!/bin/bash
# usage: run_agent.sh [model] [cluster]
# clio-agent on an ALCF model ingests the staged dataset into a fresh
# clio-core runtime with CAE, then checks the paper's claims (prompt.txt).
# Adapted from ~/sub bench/sub/run_agent_sub.sh, without its answer locks:
# the reference results in this repo are readable by the agent.
m=${1:-muse-spark-bf16}
cluster=${2:-tara}
here=$(cd "$(dirname "$0")" && pwd)
repo=$(cd "$here/../.." && pwd)
source "$here/clio_env.sh"
paper=${UCONN_PAPER:-$repo/doc/uconn.pdf}
omni=${UCONN_OMNI:-$repo/omni/uconn_field_machines.omni.yaml}
for f in "$paper" "$omni"; do [ -f "$f" ] || { echo "missing $f: run stage.sh first" >&2; exit 1; }; done
export CLIO_PREFIX=${CLIO_DEV_PREFIX:-$HOME/.local/share/clio-dev}
if curl --noproxy '*' -s -m 3 http://127.0.0.1:17800/v1/health > /dev/null; then
  echo "a clio-agent server is already on port 17800; stop it yourself first" >&2; exit 1
fi
w=$UCONN_SCRATCH/agent_runs/${cluster}_${m//\//_}_$(date +%Y%m%d_%H%M%S)
export CLIO_AGENT_HOME=$w.home
mkdir -p "$w" "$CLIO_AGENT_HOME"
cp "$here/prompt.txt" "$here/cte_read.py" "$here/clio_uconn.yaml" "$w/"
cp "$omni" "$w/omni.yaml"
case $paper in
  *.txt) cp "$paper" "$w/paper.txt" ;;   # e.g. doc/abstract.txt while the PDF is missing
  *) pdftotext -layout "$paper" "$w/paper.txt" ;;
esac
{ echo "export UCONN_PY=$UCONN_PY CLIO_SERVER_CONF=$w/clio_uconn.yaml"; cat "$here/clio_env.sh"; } > "$w/clio_env.sh"
"$here/clio_run.sh" || exit 1
V=$CLIO_PREFIX/clio-agent/.venv
# The sign-in lives in the default agent home; this run's home has none.
ALCF_INFERENCE_TOKEN=$(env -u CLIO_AGENT_HOME -u PYTHONPATH -u LD_LIBRARY_PATH "$V/bin/python" -c "from clio_agent.providers import argonne_auth as a; print(a.get_access_token(allow_interactive=False))")
export ALCF_INFERENCE_TOKEN
export CLIO_LM_PROVIDER=argonne_metis CLIO_LM_MODEL=$m
export CLIO_LM_API_BASE=https://inference-api.alcf.anl.gov/resource_server/$cluster/api/v1
export CLIO_LM_CONTEXT_WINDOW=${UCONN_CONTEXT:-1000000} CLIO_LM_MAX_TOKENS=${UCONN_MAX_TOKENS:-32768}
export CLIO_ALLOWED_ROOTS=$w CLIO_NO_UPDATE_CHECK=1 CLIO_SHELL_MAX_TIMEOUT_S=600
export CLIO_PLUGIN_STORE=${UCONN_PLUGIN_STORE:-$UCONN_SCRATCH/plugin_store}
cat > "$CLIO_AGENT_HOME/hooks.json" <<J
{"hooks": [{"id": "uconn-deliverables", "on": ["Stop"],
  "run": {"type": "command", "command": "/usr/bin/python3", "args": ["$here/deliverables_stop_hook.py", "$w", "verify.py", "answer.md"]},
  "timeoutMs": 10000, "loopLimit": 3}]}
J
export CLIO_HOOKS_CONFIG=$CLIO_AGENT_HOME/hooks.json
unset PYTHONPATH LD_LIBRARY_PATH   # clio-agent has its own venv; the agent sources clio_env.sh
"$CLIO_PREFIX/clio" start > "$w/server_start.log" 2>&1
timeout 300 bash -c 'until curl --noproxy "*" -s -m 3 http://127.0.0.1:17800/v1/health | grep -q "\"readiness\":\"ready\""; do sleep 2; done'
cd "$w" || exit 1
t0=$(date +%s)
timeout "${UCONN_TIMEOUT:-2700}" "$V/bin/clio-agent" -q "$(cat prompt.txt)" --json --workspace "$w" --port 17800 > out.json 2> stderr.log
rc=$?
t1=$(date +%s)
"$CLIO_PREFIX/clio" stop > /dev/null 2>&1
echo "{\"model\":\"$m\",\"cluster\":\"$cluster\",\"rc\":$rc,\"wall_s\":$((t1 - t0))}" | tee meta.json
echo "$w"
exit $rc
