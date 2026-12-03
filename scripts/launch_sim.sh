#!/usr/bin/env bash
set -euo pipefail
PX4_ROOT="${PX4_ROOT:-$HOME/src/PX4-Autopilot}"
source "$(dirname "${BASH_SOURCE[0]}")/_approach.sh"
PX4_BIN="$PX4_ROOT/build/px4_sitl_default/bin/px4"
[[ -x "$PX4_BIN" ]] || { echo "PX4 executable not found: $PX4_BIN"; echo "Run: ./setup/install_airframe.sh"; exit 2; }
[[ -f "$PX4_ROOT/build/px4_sitl_default/etc/init.d-posix/airframes/7001_gz_payra" ]] || { echo "Payra airframe 7001 is not installed in PX4. Run: ./setup/install_airframe.sh"; exit 3; }
cd "$PX4_ROOT"
export GZ_SIM_RESOURCE_PATH="$PWD/Tools/simulation/gz/models:$PWD/Tools/simulation/gz/worlds${GZ_SIM_RESOURCE_PATH:+:$GZ_SIM_RESOURCE_PATH}"
export SDF_PATH="$PWD/Tools/simulation/gz/models${SDF_PATH:+:$SDF_PATH}"
POSE="${PX4_GZ_MODEL_POSE:-3,0,0.535,0,0,0}"
echo "Launching Payra | design approach=$PAYRA_APPROACH | airframe=7001 model=payra world=baylands pose=$POSE"
PX4_SYS_AUTOSTART=7001 \
PX4_SIMULATOR=gz \
PX4_SIM_MODEL=gz_payra \
PX4_GZ_WORLD=baylands \
PX4_GZ_MODEL_POSE="$POSE" \
"$PX4_BIN"
