#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BRIDGE="$ROOT/controllers/winch/bridge"
rm -rf "$BRIDGE/build"
cmake -S "$BRIDGE" -B "$BRIDGE/build" -DCMAKE_BUILD_TYPE=Release
cmake --build "$BRIDGE/build" -j"$(nproc)"
echo "Built: $BRIDGE/build/fusion_hexa_winch_pub"
