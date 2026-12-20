#!/usr/bin/env bash
# Stage R4 IoT runtime sources in a separate prepared SDK tree.
set -euo pipefail

sdk=$(realpath "${1:?Usage: prepare-mi-4-iot-source.sh SDK}")
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$repo"
grep -Fxq 'CONFIG_FIRMWARE_PRODUCT_ID="MI-4"' "$sdk/trunk/.config"
test ! -e "$sdk/iot-runtime-source.json"
python3 tools/check-mi-4-board.py "$sdk" --iot-kernel-config "$sdk/trunk/linux-4.4.x/.config"
python3 tools/band-steering/prepare-nvram-snapshot.py "$sdk"
python3 tools/band-steering/prepare-nvram-commit-order.py "$sdk"
python3 tools/band-steering/prepare-nvram-flash-readback.py "$sdk"
python3 tools/band-steering/prepare-profile-integration.py "$sdk"
python3 tools/band-steering/prepare-child-reaper.py "$sdk"
python3 tools/band-steering/prepare-wifi-lifecycle.py "$sdk"
python3 tools/band-steering/prepare-profile-snapshot.py "$sdk"
for source in rc http control runtime; do
    if [ "$source" = runtime ]; then
        python3 -B tools/iot/prepare-runtime.py "$sdk" --board MI-4 --native-trunk "$sdk/trunk"
    else
        python3 -B "tools/iot/prepare-$source.py" "$sdk" --board MI-4
    fi
done
python3 -B tools/iot/prepare-iappd-policy-source.py "$sdk" --board MI-4
# Keep the real staged RC inspectable until the SDK's final romfs.post strip.
python3 - "$sdk/trunk/user/rc/Makefile" <<'PY'
import sys
from pathlib import Path

makefile = Path(sys.argv[1])
text = makefile.read_text()
changes = (
    ('\t$(STRIP) $(EXEC)\n', ''),
    ('\t$(ROMFSINST) /sbin/$(EXEC)\n', '\t$(ROMFSINST) -S /sbin/$(EXEC)\n'),
)
for old, new in changes:
    if text.count(old) != 1:
        raise SystemExit(f"Unexpected MI-4 RC recipe: {old.strip()}")
    text = text.replace(old, new, 1)
makefile.write_text(text)
PY
python3 - "$sdk/iot-runtime-source.json" <<'PY'
import json
import sys
from pathlib import Path

report = json.loads(Path(sys.argv[1]).read_text())
if report.get("board") != "MI-4" or not all(
    report.get(key) is True for key in ("configuration_snapshot_verified", "configuration_flash_readback_verified")
):
    raise SystemExit("Missing verified MI-4 native snapshot or flash readback source")
print("PASS: staged MI-4 RC, HTTP and native readback sources; target linking remains required")
PY
