#!/usr/bin/env bash
# Register the Payra hexacopter in PX4 as SITL airframe 7001, fix the simulated
# compass, then build PX4 SITL. Stock PX4 has no airframe 7001, so
# scripts/launch_sim.sh cannot start without this step. Safe to re-run.
#
#   ./setup/install_airframe.sh            # PX4_ROOT defaults to ~/src/PX4-Autopilot
#
# The compass fix (px4/px4-gz-magnetometer.patch) is for PX4 v1.17.0 with Gazebo
# Harmonic, where the magnetic declination arrives mirrored and the heading is
# about 27 degrees off in the Baylands world. Undo it with:
#   git -C "$PX4_ROOT" apply -R "$PWD/px4/px4-gz-magnetometer.patch"
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PX4_ROOT="${PX4_ROOT:-$HOME/src/PX4-Autopilot}"
AIRFRAMES="$PX4_ROOT/ROMFS/px4fmu_common/init.d-posix/airframes"
PATCH="$ROOT/px4/px4-gz-magnetometer.patch"
[[ -d "$AIRFRAMES" ]] || { echo "PX4 not found at $PX4_ROOT. Run ./setup/install_px4.sh first."; exit 2; }

install -m 755 "$ROOT/px4/7001_gz_payra" "$AIRFRAMES/7001_gz_payra"
if ! grep -q '7001_gz_payra' "$AIRFRAMES/CMakeLists.txt"; then
  sed -i 's/^\([[:space:]]*\)4001_gz_x500$/&\n\17001_gz_payra/' "$AIRFRAMES/CMakeLists.txt"
fi
grep -q '7001_gz_payra' "$AIRFRAMES/CMakeLists.txt" || {
  echo "Could not register the airframe; add 7001_gz_payra to $AIRFRAMES/CMakeLists.txt by hand."; exit 3; }

if git -C "$PX4_ROOT" apply --reverse --check "$PATCH" 2>/dev/null; then
  echo "Compass fix already applied."
elif git -C "$PX4_ROOT" apply --check "$PATCH" 2>/dev/null; then
  git -C "$PX4_ROOT" apply "$PATCH"
  echo "Compass fix applied."
else
  echo "WARNING: the compass fix does not match this PX4 version (made for v1.17.0); skipped."
fi

if [[ "${SKIP_BUILD:-0}" != 1 ]]; then
  make -C "$PX4_ROOT" px4_sitl
fi
echo "Airframe 7001_gz_payra installed."
