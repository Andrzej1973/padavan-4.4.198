#!/bin/sh
# Read-only runtime snapshot. No keys, peer identifiers, or full syslog.
if [ "$#" -gt 1 ]; then
    printf '%s\n' 'Usage: wr1200js-diagnostics [IoT request ID]' >&2
    exit 2
fi
if [ "$#" -eq 1 ]; then
    case "$1" in
        ''|*[!0123456789abcdef]*) exit 2 ;;
    esac
    [ "${#1}" -eq 32 ] || exit 2
fi

printf 'Firmware: '
nvram get firmver_sub

printf '\nWi-Fi interfaces and IoT bridge (administrative and carrier flags)\n'
for interface in ra0 ra1 ra2 rai0 rai1 br-iot; do
    if [ -e "/sys/class/net/$interface" ]; then
        flags=$(ip link show dev "$interface" 2>/dev/null | sed -n '1s/^[^<]*<\([^>]*\)>.*/\1/p')
        printf '%s: %s\n' "$interface" "${flags:-state unavailable}"
    else
        printf '%s: absent\n' "$interface"
    fi
done
if [ -L /sys/class/net/ra2/master ]; then
    master=$(readlink /sys/class/net/ra2/master)
    printf 'ra2 bridge: %s\n' "${master##*/}"
else
    printf 'ra2 bridge: none observed\n'
fi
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
dmesg | grep -E 'MT7603 (checked radio-off: result|checked CLOSE post-ACK:|AP release refused:|AP release MCU owner:|close completion refused:|main close stopped at stage|main recovery )' | tail -n 24

if [ "$#" -eq 1 ]; then
    printf '\nIoT configuration and activation stages for request %s\n' "$1"
    if [ -r /tmp/syslog.log ]; then
        cat /tmp/syslog.log
    elif command -v logread >/dev/null 2>&1; then
        logread
    else
        printf '%s\n' 'System log unavailable' >&2
    fi | awk -v request="$1" '
        BEGIN {
            activation = "IoT activation " request ": "
            configuration = "IoT configuration " request ": "
        }
        {
            offset = index($0, activation)
            if (!offset) offset = index($0, configuration)
            if (offset) print substr($0, offset)
        }
    ' | tail -n 24
fi
