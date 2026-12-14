#!/usr/bin/env bash
# Verify the pinned bundle, host import, environment, and Compose configuration.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
exec "${PYTHON_BIN:-python3}" -B "$ROOT/operations.py" check "$@"
