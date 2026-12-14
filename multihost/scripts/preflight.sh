#!/usr/bin/env bash
# Inspect host and network prerequisites. Read each JSON check for unverified conditions.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
exec "${PYTHON_BIN:-python3}" -B "$ROOT/operations.py" preflight "$@"
