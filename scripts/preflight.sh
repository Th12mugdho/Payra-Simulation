#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PX4_ROOT="${PX4_ROOT:-$HOME/src/PX4-Autopilot}"
fail=0
check_cmd(){ if command -v "$1" >/dev/null; then echo "[OK] $1"; else echo "[MISSING] $1"; fail=1; fi; }
for c in git cmake g++ gz python3 setfacl; do check_cmd "$c"; done
[[ -x "$PX4_ROOT/build/px4_sitl_default/bin/px4" ]] && echo "[OK] PX4 SITL binary" || { echo "[MISSING] PX4 SITL build"; fail=1; }
[[ -f "$PX4_ROOT/build/px4_sitl_default/etc/init.d-posix/airframes/7001_gz_payra" ]] && echo "[OK] PX4 airframe 7001" || { echo "[MISSING] PX4 airframe 7001 (./setup/install_airframe.sh)"; fail=1; }
[[ -f "$PX4_ROOT/Tools/simulation/gz/models/payra/model.sdf" ]] && echo "[OK] Payra installed" || { echo "[MISSING] Payra model"; fail=1; }
if [[ -x "$ROOT/.venv/bin/python" ]]; then
  "$ROOT/.venv/bin/python" - <<'PY' || fail=1
import cv2
from gz.transport13 import Node
from gz.msgs10.image_pb2 import Image
from mavsdk import System
assert hasattr(cv2,'aruco')
print('[OK] Python: OpenCV/ArUco + Gazebo Transport + MAVSDK')
PY
else
  echo "[MISSING] project .venv"; fail=1
fi
exit "$fail"
