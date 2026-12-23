#!/usr/bin/env bash
# Stage R4 IoT runtime sources in a separate prepared SDK tree.
set -euo pipefail

sdk=$(realpath "${1:?Usage: prepare-mi-4-iot-source.sh SDK}")
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$repo"
grep -Fxq 'CONFIG_FIRMWARE_PRODUCT_ID="MI-4"' "$sdk/trunk/.config"
test ! -e "$sdk/iot-runtime-source.json"
python3 tools/check-mi-4-board.py "$sdk" --iot-kernel-config "$sdk/trunk/linux-4.4.x/.config"
python3 - "$sdk" <<'PY'
import json
import sys
from pathlib import Path

sdk = Path(sys.argv[1])
receipt = sdk / "band-steering-source-integration.json"
if not receipt.is_file() or receipt.is_symlink():
    raise SystemExit("MI-4 IoT requires completed shared Band Steering source integration")
report = json.loads(receipt.read_text(encoding="utf-8"))
if report.get("product") != "MI-4" or report.get("preparation_complete") is not True:
    raise SystemExit("MI-4 shared Band Steering source integration is incomplete")
kernel = sdk / "trunk/linux-4.4.x/drivers/nvram/nvram.c"
if kernel.is_symlink() or not kernel.is_file():
    raise SystemExit("Prepared native MI-4 NVRAM source is missing")
source = kernel.read_text(encoding="utf-8")
if "return -ENOSPC; /* Never certify a partial snapshot. */" not in source:
    raise SystemExit("Shared native NVRAM snapshot guard is missing")
if "return -ENOSPC; /* Preserve live tuples and flash on overflow. */" not in source:
    raise SystemExit("Shared native NVRAM flash guard is missing")
header = kernel.with_name("wr-nvram-flash-wire.h")
if header.is_symlink() or not header.is_file():
    raise SystemExit("Shared native NVRAM flash readback header is missing")
print("PASS: reuse completed MI-4 Band Steering and native NVRAM preparations")
PY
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
