#!/usr/bin/env bash
# Stop containers owned by the selected single-host job and retain their data.
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"
load_settings
check_engine
text=$(docker container ls --all --quiet --filter "label=com.docker.compose.project=$PROJECT")
[[ -n "$text" ]] || {
  printf 'No containers for %s\n' "$PROJECT"
  exit 0
}
mapfile -t ids <<< "$text"

# Verify the full roster before stopping any container to avoid a partial shutdown on an ownership mismatch.
for id in "${ids[@]}"; do
  identity=$(docker inspect --format '{{index .Config.Labels "com.docker.compose.project"}}|{{index .Config.Labels "io.openswarm.deployment.owner"}}|{{index .Config.Labels "io.openswarm.deployment.run"}}' "$id")
  [[ "$identity" == "$PROJECT|openswarm-deployment|$RUN_ID" ]] || die "Ownership mismatch for $id; nothing stopped."
done
# Stop the controller before clients and peers so it cannot advance a round during shutdown.
for service in round-controller verify-fedavg verify client-a client-b sl-a sl-b sn bundle-init; do
  for id in "${ids[@]}"; do
    name=$(docker inspect --format '{{index .Config.Labels "com.docker.compose.service"}}' "$id")
    if [[ "$name" == "$service" && "$(docker inspect --format '{{.State.Running}}' "$id")" == true ]]; then
      docker container stop --timeout 30 "$id"
    fi
  done
done
printf 'Stopped only owned containers; all containers/networks/volumes retained. Recovery requires a new RUN_ID.\n'
