#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source "$(dirname "${BASH_SOURCE[0]}")/_approach.sh"
PY="${PAYRA_PYTHON:-$ROOT/.venv/bin/python}"
[[ -x "$PY" ]] || { echo "Python environment missing. Run ./setup/setup_python.sh"; exit 2; }
for _ in $(seq 1 60); do
  if gz topic -l 2>/dev/null | grep -qx '/payra/landing_camera/image'; then
    exec "$PY" "$ROOT/controllers/auto_hover/landing_auto_hover_v2.py"
  fi
  sleep 0.5
done
echo "Dedicated landing camera topic not found: /payra/landing_camera/image"
exit 3
