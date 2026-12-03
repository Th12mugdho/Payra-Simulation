#!/usr/bin/env bash
set -euo pipefail
gz topic -t /payra/camera/gimbal_yaw -m gz.msgs.Double -p "data: 0.0"
sleep 0.05
gz topic -t /payra/camera/gimbal_pitch -m gz.msgs.Double -p "data: 1.483529864"
