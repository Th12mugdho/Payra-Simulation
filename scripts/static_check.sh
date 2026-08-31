#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
find "$ROOT" -type f -name '*.sh' -not -path '*/.venv/*' -print0 | xargs -0 -n1 bash -n
while IFS= read -r -d '' py; do
  python3 -m py_compile "$py"
done < <(find "$ROOT/controllers" "$ROOT/tools" -type f -name '*.py' -print0)
python3 - "$ROOT" <<'PY'
from pathlib import Path
import json, sys, xml.etree.ElementTree as ET
root=Path(sys.argv[1])
for p in root.rglob('*.json'): json.load(open(p))
for p in [root/'models/fusion_hexa/model.core.sdf', root/'models/fusion_hexa/model.full.sdf', root/'models/fusion_hexa_landing_pad/model.sdf']:
    ET.parse(p)
print('JSON/XML parse: OK')
PY
echo "Static checks passed."
