#!/usr/bin/env bash
set -euo pipefail
for topic in \
  /fusion_hexa/camera/image \
  /fusion_hexa/landing_camera/image \
  /fusion_hexa/vision/status \
  /fusion_hexa/vision/marker_offset \
  /model/fusion_hexa_0/winch/cmd_vel; do
  echo "=== $topic ==="
  gz topic -i -t "$topic" 2>/dev/null || true
  echo
done
