#!/usr/bin/env bash
# Request a bounded log snapshot from containers owned by the selected job.
# The JSON capture marks truncation and accepts an absolute UTC timestamp filter.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
exec "${PYTHON_BIN:-python3}" -B "$ROOT/operations.py" logs "$@"
