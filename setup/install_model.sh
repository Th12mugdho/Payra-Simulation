#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PX4_ROOT="${PX4_ROOT:-$HOME/src/PX4-Autopilot}"
PROFILE="${1:-core}"

case "$PROFILE" in
  core|full) ;;
  *) echo "Usage: $0 [core|full]"; exit 2;;
esac

MODELS="$PX4_ROOT/Tools/simulation/gz/models"
WORLDS="$PX4_ROOT/Tools/simulation/gz/worlds"
[[ -d "$MODELS" ]] || { echo "PX4 Gazebo models directory not found: $MODELS"; exit 3; }
[[ -f "$WORLDS/baylands.sdf" ]] || { echo "PX4 Baylands world not found: $WORLDS/baylands.sdf"; exit 4; }

DST="$MODELS/fusion_hexa"
if [[ -d "$DST" ]]; then
  mv "$DST" "${DST}.backup.$(date +%Y%m%d_%H%M%S)"
fi
mkdir -p "$DST"
cp -a "$ROOT/models/fusion_hexa/meshes" "$DST/"
cp "$ROOT/models/fusion_hexa/model.config" "$DST/model.config"
cp "$ROOT/models/fusion_hexa/model.${PROFILE}.sdf" "$DST/model.sdf"

rm -rf "$MODELS/fusion_hexa_landing_pad"
cp -a "$ROOT/models/fusion_hexa_landing_pad" "$MODELS/fusion_hexa_landing_pad"
python3 "$ROOT/tools/patch_baylands_landing_pad.py" --world "$WORLDS/baylands.sdf" --x 8 --y 0 --z 0.02

echo
echo "Installed Fusion Hexa profile: $PROFILE"
if [[ "$PROFILE" == full ]]; then
  cat <<'EOF'
WARNING: the full SDF references four custom FusionHexa system plugins whose
source was not present in the supplied archives. New machines will report
missing plugin libraries until those sources are recovered/built.
EOF
fi
