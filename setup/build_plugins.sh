#!/usr/bin/env bash
# Build the Gazebo winch plugin (plugins/winch) and install it where Gazebo
# looks for system plugins. Needed by the `full` models.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="${PAYRA_PLUGIN_DIR:-$HOME/.gz/sim/plugins}"
BUILD="${PAYRA_PLUGIN_BUILD:-$ROOT/plugins/winch/build}"
cmake -S "$ROOT/plugins/winch" -B "$BUILD" -DCMAKE_BUILD_TYPE=Release
cmake --build "$BUILD" -j"$(nproc)"
mkdir -p "$DEST"
# Keep an existing build (it may be the original binary) instead of overwriting it.
if [[ -f "$DEST/libFusionHexaWinch.so" ]] && ! cmp -s "$BUILD/libFusionHexaWinch.so" "$DEST/libFusionHexaWinch.so"; then
  BACKUP="$DEST/libFusionHexaWinch.so.backup.$(date +%Y%m%d_%H%M%S)"
  mv "$DEST/libFusionHexaWinch.so" "$BACKUP"
  echo "Previous plugin kept as $BACKUP"
fi
cp "$BUILD/libFusionHexaWinch.so" "$DEST/"
echo "Installed $DEST/libFusionHexaWinch.so (restart Gazebo to load it)"
