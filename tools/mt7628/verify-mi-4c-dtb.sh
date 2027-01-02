#!/usr/bin/env bash
# Check the compiled probe's OEM flash and Ethernet contract.
set -euo pipefail

dtb=${1:?Compiled Mi Router 4C DTB is required}
radio_status=${2:-disabled}
case "$radio_status" in
    disabled|okay) ;;
    *) echo "Invalid expected WMAC status: $radio_status" >&2; exit 1 ;;
esac
flash=/palmbus@10000000/spi@b00/flash@0/partitions

expect() {
    local type=$1 node=$2 property=$3 expected=$4 actual
    actual=$(fdtget -t "$type" "$dtb" "$node" "$property")
    if [[ "$actual" != "$expected" ]]; then
        printf '%s %s: expected "%s", got "%s"\n' "$node" "$property" "$expected" "$actual" >&2
        return 1
    fi
}

expect s / compatible 'xiaomi,mi-router-4c ralink,mt7628an-soc'
expect x /memory@0 reg '0 4000000'
uart=/palmbus@10000000/uartlite@c00
expect s /aliases serial0 "$uart"
expect s /chosen stdout-path 'serial0:115200n8'
expect x "$uart" interrupts '14'
expect x "$uart" reg-io-width '4'
gpio=/palmbus@10000000/gpio@600
expect x "$gpio" reg '600 100'
for bank in 0 1; do
    expect x "$gpio/bank@$bank" reg "$bank"
    expect x "$gpio/bank@$bank" gpio-controller ''
done
gpio0=$(fdtget -t x "$dtb" "$gpio/bank@0" phandle)
gpio1=$(fdtget -t x "$dtb" "$gpio/bank@1" phandle)
expect s /keys compatible 'gpio-keys-polled'
expect x /keys/reset linux,code '198'
expect x /keys/reset gpios "$gpio1 6 1"
expect x /leds/power-blue gpios "$gpio0 b 1"
expect x /leds/power-yellow gpios "$gpio1 c 1"
expect x /esw@10110000 mediatek,portmap '3d'
expect x /esw@10110000 mediatek,portdisable '29'
case "${3:-oem}" in
    oem)
        partition_count=7
        factory_offset=30000
        partition_map='0 20000 bootloader
20000 10000 config
30000 10000 Factory
40000 10000 crash
50000 10000 cfg_bak
60000 100000 overlay
160000 ea0000 firmware'
        ;;
    breed-candidate)
        partition_count=5
        factory_offset=40000
        partition_map='0 30000 Bootloader
30000 10000 Config
40000 10000 Factory
50000 f70000 firmware
fc0000 40000 Storage'
        ;;
    *) echo "Invalid device tree layout" >&2; exit 1 ;;
esac
test "$(fdtget -l "$dtb" "$flash" | wc -l)" -eq "$partition_count"
wmac=/wmac@10300000
factory=$(fdtget -t x "$dtb" "$flash/partition@$factory_offset" phandle)
expect s "$wmac" compatible 'mediatek,mt7628-wmac'
expect x "$wmac" reg '10300000 100000'
expect x "$wmac" interrupts '6'
expect x "$wmac" mediatek,mtd-eeprom "$factory 0"
expect s "$wmac" status "$radio_status"

while read -r offset size label; do
    node="$flash/partition@$offset"
    expect x "$node" reg "$offset $size"
    expect s "$node" label "$label"
    expect x "$node" read-only ''
done <<< "$partition_map"
