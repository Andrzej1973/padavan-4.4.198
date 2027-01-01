#!/usr/bin/env bash
# Check the compiled WR840N v4 probe's flash and radio contract.
set -euo pipefail

dtb=${1:?Compiled TL-WR840N v4 probe DTB is required}
flash=/palmbus@10000000/spi@b00/flash@0
wmac=/wmac@10300000

expect() {
    local type=$1 node=$2 property=$3 expected=$4 actual
    actual=$(fdtget -t "$type" "$dtb" "$node" "$property")
    if [[ "$actual" != "$expected" ]]; then
        printf '%s %s: expected "%s", got "%s"\n' "$node" "$property" "$expected" "$actual" >&2
        return 1
    fi
}

expect s / compatible 'tplink,tl-wr840n-v4 padavan,mt7628an ralink,mt7628an-soc'
expect x /memory@0 reg '0 4000000'
expect x /esw@10110000 mediatek,portmap 3e
expect x /esw@10110000 mediatek,portdisable 20
gpio=/palmbus@10000000/gpio@600/bank@1
bank=$(fdtget -t x "$dtb" "$gpio" phandle)
expect x "$gpio" reg 1
expect x /gpio-keys-polled/reset gpios "$bank 6 1"
expect x /gpio-keys-polled/reset linux,code 198
while read -r led pin; do
    expect x "/leds/$led" gpios "$bank $pin 1"
done <<'LEDS'
power 4
lan 9
wan b
wlan c
wps 5
LEDS
test "$(fdtget -l "$dtb" "$flash" | wc -l)" -eq 6
while read -r offset size label; do
    node="$flash/partition@$offset"
    expect x "$node" reg "$offset $size"
    expect s "$node" label "$label"
    expect x "$node" read-only ''
done <<'PARTITIONS'
0 20000 Bootloader
20000 7a0000 firmware
7c0000 10000 Config
7d0000 10000 Romfile
7e0000 10000 Rom
7f0000 10000 Factory
PARTITIONS

factory=$(fdtget -t x "$dtb" "$flash/partition@7f0000" phandle)
expect x "$wmac" mediatek,mtd-eeprom "$factory 0"
expect s "$wmac" status disabled

# Check the archived stock-loader recovery payload against the compiled
# partition map. This models the documented copy, without running U-Boot.
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
read -r start length <<< "$(fdtget -t x "$dtb" "$flash/partition@20000" reg)"
read -r config_start _ <<< "$(fdtget -t x "$dtb" "$flash/partition@7c0000" reg)"
python3 - "$root" "$start" "$length" "$config_start" <<'PYRECOVERY'
import hashlib
from pathlib import Path
import struct
import sys
import zipfile

root = Path(sys.argv[1])
start, length, config_start = (int(value, 16) for value in sys.argv[2:])
archive = root / ".internal/firmware/reference/router-archives/WR840N-reference-materials/mtk_openwrt.zip"
member = "openwrt-ramips-mt76x8-tl-wr840n-v4-squashfs-tftp-recovery.bin"
with zipfile.ZipFile(archive) as source:
    image = source.read(member)

if hashlib.sha256(image).hexdigest() != "ba721ff951ef6bd5df2c9b88f5a5514b0d3f3a72b66c1517c026a96fdba3e540":
    raise SystemExit("Unexpected historical recovery image")
if len(image) != start + length or len(image) > config_start or any(image[:start]):
    raise SystemExit("Historical recovery image does not fit the stock firmware window")
if image[start:start + 4] != bytes.fromhex("03000000"):
    raise SystemExit("Historical recovery payload has no TP-Link v3 header")
if struct.unpack_from(">I", image, start + 0x34)[0] != 0x08400004:
    raise SystemExit("Historical recovery payload is for another board")
print("PASS: verified the historical recovery payload fits the compiled WR840N firmware window")
PYRECOVERY
