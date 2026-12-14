#!/usr/bin/env bash
# Start one approved stage. Leave failed resources in place for inspection.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
exec "${PYTHON_BIN:-python3}" -B "$ROOT/operations.py" start "$@"
