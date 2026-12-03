#!/usr/bin/env bash
set -euo pipefail
for topic in \
  /payra/camera/image \
  /payra/landing_camera/image \
  /payra/vision/status \
  /payra/vision/marker_offset \
  /model/payra_0/winch/cmd_vel; do
  echo "=== $topic ==="
  gz topic -i -t "$topic" 2>/dev/null || true
  echo
done
