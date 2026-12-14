#!/usr/bin/env bash
# Report IDs and states after verifying each container's host and job labels.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
exec "${PYTHON_BIN:-python3}" -B "$ROOT/operations.py" status "$@"
