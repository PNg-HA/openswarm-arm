#!/usr/bin/env bash
# Stop the verified container IDs on this host and retain the network and storage.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
exec "${PYTHON_BIN:-python3}" -B "$ROOT/operations.py" stop "$@"
