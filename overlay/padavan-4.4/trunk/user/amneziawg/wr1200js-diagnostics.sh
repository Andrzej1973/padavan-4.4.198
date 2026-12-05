#!/bin/sh
# Read-only runtime snapshot. No keys, peer identifiers, or full syslog.
printf 'Firmware: '
nvram get firmver_sub

printf '\nWi-Fi interfaces (administrative and carrier flags)\n'
for interface in ra0 ra1 ra2 rai0; do
    ip link show dev "$interface" 2>/dev/null | head -n 1
done
printf '\nIoT runtime flags\n'
for key in wr_iot_profile_t wr_iot_network_t wr_iot_firewall_t; do
    value=$(nvram get "$key")
    printf '%s=%s\n' "$key" "${value:-unset}"
done

printf '\nVPN handshake counts within 180 seconds\n'
now=$(date +%s)
for interface in wg1 wg2; do
    case "$interface" in
        wg1) tool=/usr/bin/awg ;;
        wg2) tool=/usr/bin/wg-standard ;;
    esac
    if handshakes=$("$tool" show "$interface" latest-handshakes 2>/dev/null); then
        printf '%s\n' "$handshakes" | awk -v now="$now" -v iface="$interface" '
            $2 ~ /^[0-9]+$/ && $2 > 0 && $2 <= now && now - $2 <= 180 { fresh++ }
            END { printf "%s: %d\n", iface, fresh }
        '
    else
        printf '%s: unavailable\n' "$interface"
    fi
done

printf '\nRecent MT7603 transitions\n'
dmesg | grep -E 'MT7603 (checked radio-off: result|checked CLOSE post-ACK:|AP release refused:|close completion refused:|main close stopped at stage)' | tail -n 24
