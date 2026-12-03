#!/usr/bin/env bash
set -euo pipefail
PX4_ROOT="${PX4_ROOT:-$HOME/src/PX4-Autopilot}"
PX4_TAG="${PX4_TAG:-v1.17.0}"

if [[ ! -d "$PX4_ROOT/.git" ]]; then
  mkdir -p "$(dirname "$PX4_ROOT")"
  git clone --branch "$PX4_TAG" --recursive https://github.com/PX4/PX4-Autopilot.git "$PX4_ROOT"
else
  echo "PX4 repository already exists: $PX4_ROOT"
  echo "Leaving the current checkout unchanged. Requested baseline: $PX4_TAG"
  git -C "$PX4_ROOT" submodule update --init --recursive
fi

bash "$PX4_ROOT/Tools/setup/ubuntu.sh" --no-nuttx

echo
echo "PX4 simulation toolchain installation completed."
echo "A reboot/log-out may be required by the upstream setup."
echo "Next: ./setup/install_airframe.sh (adds the Payra airframe and builds PX4 SITL)"
