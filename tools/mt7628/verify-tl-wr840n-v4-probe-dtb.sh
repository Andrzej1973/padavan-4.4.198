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
