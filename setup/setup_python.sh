#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="$ROOT/.venv"

if [[ ! -d "$VENV" ]]; then
  python3 -m venv --system-site-packages "$VENV"
fi
"$VENV/bin/python" -m pip install --upgrade pip
"$VENV/bin/python" -m pip install -r "$ROOT/requirements.txt"

if ! "$VENV/bin/python" - <<'PY'
import cv2
assert hasattr(cv2, 'aruco')
print('OpenCV', cv2.__version__, 'with ArUco: OK')
PY
then
  echo "System OpenCV lacks ArUco; installing contrib build in the venv."
  "$VENV/bin/python" -m pip install -r "$ROOT/requirements-opencv-contrib.txt"
fi

"$VENV/bin/python" - <<'PY'
import cv2, numpy
from mavsdk import System
from gz.transport13 import Node
from gz.msgs10.image_pb2 import Image
print('Python environment OK')
print('OpenCV :', cv2.__version__)
print('NumPy  :', numpy.__version__)
print('MAVSDK : import OK')
print('Gazebo Python Transport: OK')
PY
