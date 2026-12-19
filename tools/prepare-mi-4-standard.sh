#!/usr/bin/env bash
# Stage the MI-4 Standard profile in a dedicated, unbuilt SDK checkout.
set -euo pipefail

sdk=$(realpath "${1:?Usage: prepare-mi-4-standard.sh SDK}")
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$repo"
python3 tools/check-mi-4-board.py "$sdk"

if [ -e "$sdk/trunk/.config" ]; then
    echo "Expected a clean SDK without trunk/.config: $sdk" >&2
    exit 1
fi

# Match the Standard package baseline while disabling USB hardware services.
python3 - "$sdk/trunk/.config" <<'PY'
import sys
from pathlib import Path

source = Path("configs.build/wr1200js.config").read_text()
changes = (
    ('CONFIG_FIRMWARE_PRODUCT_ID="WR1200JS"', 'CONFIG_FIRMWARE_PRODUCT_ID="MI-4"'),
    ("CONFIG_FIRMWARE_ENABLE_USB=y", "CONFIG_FIRMWARE_ENABLE_USB=n"),
    ("CONFIG_FIRMWARE_INCLUDE_HID=y", "CONFIG_FIRMWARE_INCLUDE_HID=n"),
    ("CONFIG_FIRMWARE_INCLUDE_U2EC=y", "CONFIG_FIRMWARE_INCLUDE_U2EC=n"),
    ("CONFIG_FIRMWARE_INCLUDE_USBIP=y", "CONFIG_FIRMWARE_INCLUDE_USBIP=n"),
)
lines = source.splitlines()
for before, after in changes:
    if lines.count(before) != 1:
        raise SystemExit(f"Unexpected Standard selector: {before}")
    lines[lines.index(before)] = after
if lines.count("CONFIG_FIRMWARE_INCLUDE_SQM=n") != 1:
    raise SystemExit("Expected the Standard profile without SQM")
with Path(sys.argv[1]).open("x", encoding="utf-8") as config:
    config.write("\n".join(lines) + "\n")
PY

kernel="$sdk/trunk/linux-4.4.x"
board_config="$sdk/trunk/configs/boards/MI-4/kernel-4.4.x.config"
# The SDK's FULLCONENAT target consumes the conntrack event notifier.
if grep -Eq '^CONFIG_NETFILTER_XT_TARGET_FULLCONENAT=(y|m)$' "$board_config"; then
    bash "$kernel/scripts/config" --file "$board_config" --enable NF_CONNTRACK_EVENTS
fi
bash tools/mt7612e-wnm.sh prepare "$kernel"
python3 tools/prepare-wifi-kvr-config.py "$sdk"
echo "Prepared the MI-4 Standard package profile and 5 GHz WNM sources"
