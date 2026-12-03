#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$(dirname "${BASH_SOURCE[0]}")/_approach.sh"
PY="${PAYRA_PYTHON:-$ROOT/.venv/bin/python}"
[[ -x "$PY" ]] || { echo "Python environment missing. Run ./setup/setup_python.sh"; exit 2; }
exec "$PY" "$ROOT/controllers/vision/payra_vision.py" "$@"
