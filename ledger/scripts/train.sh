#!/usr/bin/env bash
# Run one training job on this node: SL + ML, until the ML finishes.
# Run it on every node with the SAME <context>; a fresh context per job.
#   ledger/scripts/train.sh <node-dir> <context>
# Optional env: ROUNDS (30), SYNC_EVERY (5), MERGE (mean), MIN_PEERS (all nodes),
#               USER_IMAGE (default from node.env).
source "$(dirname "$0")/common.sh"
[[ $# -eq 2 ]] || die "usage: $(basename "$0") <node-dir> <context>"
load_node "$1"
JOB_CONTEXT="$2"
[[ "$JOB_CONTEXT" =~ ^[A-Za-z0-9._-]{1,64}$ ]] || die "context must match [A-Za-z0-9._-]{1,64}"
export JOB_CONTEXT MIN_PEERS="${MIN_PEERS:-$N_NODES}"
export JOB_DIR="$NODE_DIR/jobs/$JOB_CONTEXT"
[[ ! -e "$JOB_DIR/out/result.json" ]] || die "job $JOB_CONTEXT already ran here ($JOB_DIR). Use a new context."
sn_get /is_up | grep -q server-up || die "local SN is not up; run ledger/scripts/up.sh first"
mkdir -p "$JOB_DIR/fifo" "$JOB_DIR/sl-data" "$JOB_DIR/out"

echo "job ${JOB_CONTEXT} on ${NODE_NAME}: min_peers=${MIN_PEERS} merge=${MERGE} rounds=${ROUNDS}"
set +e
dc --env-file "$NODE_DIR/node.env" --profile job up --no-deps --exit-code-from ml sl ml
rc=$?
set -e
dc --env-file "$NODE_DIR/node.env" --profile job logs --no-color sl > "$JOB_DIR/sl.log" 2>&1 || true
dc --env-file "$NODE_DIR/node.env" --profile job rm -f -s sl ml >/dev/null 2>&1 || true
[[ $rc -eq 0 && -s "$JOB_DIR/out/result.json" ]] || die "job failed (exit $rc). SL log: $JOB_DIR/sl.log"
echo "result: $JOB_DIR/out/result.json"
python3 -c 'import json,sys
r=json.load(open(sys.argv[1]))
print("  local only (before 1st merge):", {k: round(v,3) for k,v in r["local_only_after_first_block"].items()})
print("  after swarm                   :", {k: round(v,3) for k,v in r["final_after_swarm"].items()})
print("  merges:", r["merges"], " coef_checksum:", r["coef_checksum"], " wall:", r["wall_seconds"], "s")' "$JOB_DIR/out/result.json"
