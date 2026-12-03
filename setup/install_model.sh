#!/usr/bin/env bash
# Install the Payra model into PX4's Gazebo model directory.
#
#   ./setup/install_model.sh [core|full] [A|B]
#
#   core  flight model + cameras, no payload (same for A and B)
#   full  complete model with payload box and winch; the payload differs
#         between Design Approach A and B
#   A|B   design approach (default: B). Recorded so the run scripts can label
#         their output with the active approach.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PX4_ROOT="${PX4_ROOT:-$HOME/src/PX4-Autopilot}"
PROFILE="${1:-core}"
APPROACH="$(echo "${2:-B}" | tr '[:lower:]' '[:upper:]')"

case "$PROFILE" in
  core|full) ;;
  *) echo "Usage: $0 [core|full] [A|B]"; exit 2;;
esac
case "$APPROACH" in
  A|B) ;;
  *) echo "Usage: $0 [core|full] [A|B]"; exit 2;;
esac

if [[ "$PROFILE" == core ]]; then
  SRC_SDF="$ROOT/models/payra/model.core.sdf"
else
  SRC_SDF="$ROOT/models/payra/approach_${APPROACH}/model.full.sdf"
fi
[[ -f "$SRC_SDF" ]] || { echo "Model SDF not found: $SRC_SDF"; exit 5; }

# A clone made without Git LFS holds small text pointers instead of meshes.
if head -c 40 "$ROOT/models/payra/meshes/hex_frame.stl" | grep -q 'git-lfs'; then
  echo "The 3D meshes were not downloaded. Run: git lfs install && git lfs pull"; exit 6
fi

MODELS="$PX4_ROOT/Tools/simulation/gz/models"
WORLDS="$PX4_ROOT/Tools/simulation/gz/worlds"
[[ -d "$MODELS" ]] || { echo "PX4 Gazebo models directory not found: $MODELS"; exit 3; }
[[ -f "$WORLDS/baylands.sdf" ]] || { echo "PX4 Baylands world not found: $WORLDS/baylands.sdf"; exit 4; }

DST="$MODELS/payra"
if [[ -d "$DST" ]]; then
  mv "$DST" "${DST}.backup.$(date +%Y%m%d_%H%M%S_%N)"
fi
mkdir -p "$DST"
cp -a "$ROOT/models/payra/meshes" "$DST/"
cp "$ROOT/models/payra/model.config" "$DST/model.config"
cp "$SRC_SDF" "$DST/model.sdf"
printf '%s\n%s\n' "$APPROACH" "$PROFILE" > "$DST/PAYRA_APPROACH"

rm -rf "$MODELS/payra_landing_pad"
cp -a "$ROOT/models/payra_landing_pad" "$MODELS/payra_landing_pad"
python3 "$ROOT/tools/patch_baylands_landing_pad.py" --world "$WORLDS/baylands.sdf" --x 8 --y 0 --z 0.02

echo
echo "Installed Payra | design approach: $APPROACH | profile: $PROFILE"
if [[ "$PROFILE" == full && ! -f "${PAYRA_PLUGIN_DIR:-$HOME/.gz/sim/plugins}/libFusionHexaWinch.so" ]]; then
  echo "NOTE: the winch plugin is not installed yet. Run: ./setup/build_plugins.sh"
fi
