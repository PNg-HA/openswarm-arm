#!/usr/bin/env bash
# Run the evidence verifier in the SWOP image after the clients and controller finish.
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"
load_settings
check_engine
dc config --quiet
# Retain the verifier container so its output remains available as evidence.
dc --profile tools run --no-deps --pull never --name "$PROJECT-verification" verify
