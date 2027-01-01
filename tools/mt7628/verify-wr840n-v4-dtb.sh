#!/usr/bin/env bash
# Verify ranges and Factory-relative bindings in the read-only WR840N v4 probe.
set -euo pipefail

dtb=${1:?Compiled WR840N v4 DTB required}
partitions=/palmbus@10000000/spi@b00/flash@0/partitions

expect() {
    local actual
    actual=$(fdtget -t "$1" "$dtb" "$2" "$3")
    if [[ "$actual" != "$4" ]]; then
        printf '%s %s: expected "%s", got "%s"\n' "$2" "$3" "$4" "$actual" >&2
        return 1
    fi
}

expect s / compatible 'tplink,tl-wr840n-v4 ralink,mt7628an-soc'
expect x /esw@10110000 mediatek,portmap '3e'
expect s /wmac@10300000 status disabled
test "$(fdtget -l "$dtb" "$partitions" | wc -l)" -eq 6
while read -r start size name; do
    node="$partitions/partition@$start"
    expect x "$node" reg "$start $size"
    expect s "$node" label "$name"
    expect x "$node" read-only ''
done <<'MAP'
0 20000 Bootloader
20000 760000 firmware
780000 40000 Storage
7c0000 10000 StockConfig
7d0000 20000 FactoryData
7f0000 10000 Factory
MAP
factory=$(fdtget -t x "$dtb" "$partitions/partition@7f0000" phandle)
mac_data=$(fdtget -t x "$dtb" "$partitions/partition@7d0000" phandle)
expect x /wmac@10300000 mediatek,mtd-eeprom "$factory 0"
expect x /wmac@10300000 mtd-mac-address "$mac_data f100"
expect x /ethernet@10100000 mtd-mac-address "$mac_data f100"
printf '%s\n' 'PASS: WR840N v4 probe flash and calibration bindings'
