#!/usr/bin/env bash
# Stage Classic IoT only after the R4 runtime executables and radio module exist.
set -euo pipefail

sdk=$(realpath "${1:?Usage: stage-mi-4-iot-romfs.sh SDK TARGET_NM NEW_REPORT RADIO_BUILD_EVIDENCE}")
nm=$(realpath "${2:?Target nm is required}")
report=$(realpath -m "${3:?New report path is required}")
radio_evidence=$(realpath "${4:?Radio build evidence directory is required}")
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
romfs="$sdk/trunk/romfs"
test ! -e "$report"
board=${5:-MI-4}
case "$board" in MI-4|RT-AC1200GU|SNR-ME1|MI-R3Gv2) ;; *) exit 2 ;; esac
grep -Fxq "CONFIG_FIRMWARE_PRODUCT_ID=\"$board\"" "$sdk/trunk/.config"
test -x "$romfs/sbin/rc"
test -x "$romfs/usr/sbin/httpd"

rc_symbols=$("$nm" --defined-only "$romfs/sbin/rc")
for symbol in wr_iot_rc_dispatch wr_iot_rc_boot_arm wr_iot_rc_save_backend_install; do
    grep -Eq "[[:space:]][Tt][[:space:]]${symbol}$" <<< "$rc_symbols"
done
for route in view edit_ram edit_auto edit_save edit_runtime; do
    grep -aFq "wr_iot_${route}.cgi" "$romfs/usr/sbin/httpd"
done
radio=$(find "$romfs/lib/modules" -type f -name mt76x3_ap.ko -print)
test -s "$radio"
cmp -s "$sdk/trunk/linux-4.4.x/.config" "$radio_evidence/kernel.config" || {
    echo "R4 IoT radio was built with a different kernel config" >&2
    exit 1
}
python3 - "$radio" "$radio_evidence/target-result.json" <<'PY'
import hashlib
import json
import sys
from pathlib import Path

module, receipt = map(Path, sys.argv[1:])
report = json.loads(receipt.read_text())
if (report.get("target_module_linked") is not True
        or report.get("module_bytes") != module.stat().st_size
        or report.get("module_sha256") != hashlib.sha256(module.read_bytes()).hexdigest()):
    raise SystemExit("Packaged R4 IoT module does not match the target link evidence")
PY
radio_symbols=$("$nm" --defined-only "$radio")
grep -Eq '[[:space:]][Tt][[:space:]]wr_iot_mt7603_closed_probe$' <<< "$radio_symbols"

python3 -B "$repo/tools/iot/stage-classic-config-romfs.py" "$romfs" \
    "$sdk/iot-edit-view-source.json" --board "$board" --report "$report"
