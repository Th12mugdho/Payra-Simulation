#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="${FUSION_HEXA_PYTHON:-$ROOT/.venv/bin/python}"
[[ -x "$PY" ]] || { echo "Python environment missing. Run ./setup/setup_python.sh"; exit 2; }
exec "$PY" "$ROOT/controllers/vision/fusion_hexa_vision.py" "$@"
