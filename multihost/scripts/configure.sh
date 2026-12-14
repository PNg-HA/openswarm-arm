#!/usr/bin/env bash
# Generate a fresh environment file from the pinned host import.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
exec "${PYTHON_BIN:-python3}" -B "$ROOT/operations.py" configure "$@"
