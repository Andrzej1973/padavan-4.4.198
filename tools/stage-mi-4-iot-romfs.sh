#!/usr/bin/env bash
# Stage Classic IoT only after the R4 runtime executables and radio module exist.
set -euo pipefail

sdk=$(realpath "${1:?Usage: stage-mi-4-iot-romfs.sh SDK TARGET_NM NEW_REPORT}")
nm=$(realpath "${2:?Target nm is required}")
report=$(realpath -m "${3:?New report path is required}")
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
romfs="$sdk/trunk/romfs"
test ! -e "$report"
grep -Fxq 'CONFIG_FIRMWARE_PRODUCT_ID="MI-4"' "$sdk/trunk/.config"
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
radio_symbols=$("$nm" --defined-only "$radio")
grep -Eq '[[:space:]][Tt][[:space:]]wr_iot_mt7603_closed_probe$' <<< "$radio_symbols"

python3 -B "$repo/tools/iot/stage-classic-config-romfs.py" "$romfs" \
    "$sdk/iot-edit-view-source.json" --board MI-4 --report "$report"
