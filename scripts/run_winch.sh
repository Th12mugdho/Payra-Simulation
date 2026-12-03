#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PX4_ROOT="${PX4_ROOT:-$HOME/src/PX4-Autopilot}"
source "$(dirname "${BASH_SOURCE[0]}")/_approach.sh"
BIN="$ROOT/controllers/winch/bridge/build/payra_winch_pub"
if [[ ! -x "$BIN" ]]; then
  echo "Winch publisher bridge is not built; building now."
  "$ROOT/setup/build_winch_bridge.sh"
fi
exec python3 "$ROOT/controllers/winch/winch_controller.py" "$@"
