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
python3 -B - "$root" "$start" "$length" "$config_start" <<'PYRECOVERY'
import hashlib
from pathlib import Path
import struct
import sys
import zipfile

root = Path(sys.argv[1])
sys.path.insert(0, str(root / "tools/mt7628"))
from tplink_image import digest, header, MD5_OFFSET

start, length, config_start = (int(value, 16) for value in sys.argv[2:])
archive = root / ".internal/firmware/reference/router-archives/WR840N-reference-materials/mtk_openwrt.zip"
member = "openwrt-ramips-mt76x8-tl-wr840n-v4-squashfs-tftp-recovery.bin"
with zipfile.ZipFile(archive) as source:
    image = source.read(member)

if hashlib.sha256(image).hexdigest() != "ba721ff951ef6bd5df2c9b88f5a5514b0d3f3a72b66c1517c026a96fdba3e540":
    raise SystemExit("Unexpected historical recovery image")
def is_firmware_only_recovery(data):
    if len(data) != start + length or len(data) > config_start or any(data[:start]):
        return False
    if data[start:start + 4] != bytes.fromhex("03000000"):
        return False
    payload = data[start:]
    fields = header(payload)
    if (fields["hw_id"] != 0x08400004 or fields["fw_length"] != length
            or fields["boot_ofs"] != 0 or fields["boot_len"] != 0):
        return False
    return payload[MD5_OFFSET:MD5_OFFSET + 16] == digest(payload)


if not is_firmware_only_recovery(image):
    raise SystemExit("Historical recovery is outside the tested WR840N firmware-only format")

stock = (archive.parent / "TP-Link/TL-WR840N-V4/firmware/stock"
         / "TL-WR840Nv4_RU_0.9.1_3.16_up_boot_170407_rel44306.bin").read_bytes()
if struct.unpack_from(">I", stock, 0x88)[0] == 0:
    raise SystemExit("The OEM update fixture no longer contains a bootloader")
if is_firmware_only_recovery(stock):
    raise SystemExit("OEM update containing a bootloader was accepted as firmware-only recovery")

# Isolate the header guard from the wrapper-size and padding checks.
with_bootloader = bytearray(image)
struct.pack_into(">2I", with_bootloader, start + 0x84, 0, 0x18224)
with_bootloader[start + MD5_OFFSET:start + MD5_OFFSET + 16] = digest(with_bootloader[start:])
if is_firmware_only_recovery(with_bootloader):
    raise SystemExit("A bootloader-bearing header was accepted inside the recovery wrapper")
corrupted = bytearray(image)
corrupted[-1] ^= 1
if is_firmware_only_recovery(corrupted):
    raise SystemExit("Recovery accepted a corrupted firmware payload")
print("PASS: historical recovery bounds and checksum; bootloader and corruption negatives rejected")
PYRECOVERY
