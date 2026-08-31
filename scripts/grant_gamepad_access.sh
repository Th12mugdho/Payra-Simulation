#!/usr/bin/env bash
set -euo pipefail
CFG="$HOME/.config/fusion_hexa/winch_gamepad.json"
[[ -f "$CFG" ]] || { echo "No gamepad config. Run ./scripts/setup_gamepad.sh first."; exit 2; }
DEVICE="$(python3 - <<'PY'
import json, os
p=os.path.expanduser('~/.config/fusion_hexa/winch_gamepad.json')
print(json.load(open(p))['path'])
PY
)"
[[ -e "$DEVICE" ]] || { echo "Configured device no longer exists: $DEVICE"; echo "Rerun setup_gamepad.sh"; exit 3; }
echo "Granting current user read/write access to: $DEVICE"
sudo setfacl -m "u:$USER:rw" "$DEVICE"
python3 - <<'PY'
import json, os
p=os.path.expanduser('~/.config/fusion_hexa/winch_gamepad.json')
cfg=json.load(open(p)); fd=os.open(cfg['path'], os.O_RDONLY|os.O_NONBLOCK); os.close(fd)
print('CONTROLLER ACCESS OK:', cfg['path'])
PY
