#!/bin/sh
# Invoked by the serialized Classic radio lifecycle after LAN setup.
set -eu
umask 077

state=/var/run/mi-4c-ap
control="$state/control"
config="$state/hostapd.conf"
if [ "${1:-}" = --status ]; then
    [ -r "$config" ] || exit 1
    interface=$(sed -n 's/^interface=//p' "$config")
    case "$interface" in
        ""|*[!a-zA-Z0-9_-]*|????????????????*) exit 1 ;;
    esac
    [ -S "$control/$interface" ] || exit 1
    /sbin/hostapd_cli -p "$control" -i "$interface" status 2>/dev/null |
        grep -qx 'state=ENABLED'
    exit "$?"
fi
mode=apply
if [ "${1:-}" = --off ]; then
    mode=off
    shift
fi
interface=${1:-}
radio_loaded=0

if [ -z "$interface" ]; then
    if [ "$mode" = apply ] && [ "$(nvram get rt_radio_x)" = 1 ]; then
        /sbin/load-mi-4c-radio
        radio_loaded=1
        for netdev in /sys/class/net/*; do
            [ -d "$netdev/phy80211" ] || continue
            driver=$(readlink "$netdev/phy80211/device/driver") || continue
            [ "${driver##*/}" = mt76_wmac ] || continue
            [ "$(cat "$netdev/type")" = 1 ] || continue
            if [ -n "$interface" ]; then
                echo "Multiple MT7628 interfaces found; Main AP interface is ambiguous" >&2
                exit 1
            fi
            interface=${netdev##*/}
        done
        if [ -z "$interface" ]; then
            echo "No MT7628 wireless interface registered" >&2
            exit 1
        fi
    elif [ -f "$config" ]; then
        interface=$(sed -n 's/^interface=//p' "$config")
    else
        exit 0
    fi
fi
case "$interface" in
    ""|*[!a-zA-Z0-9_-]*|????????????????*) echo "Invalid Wi-Fi interface name" >&2; exit 1 ;;
esac

mkdir -p "$state"
candidate=$(mktemp "$state/hostapd.XXXXXX")
previous=
trap 'rm -f -- "$candidate"; [ -z "$previous" ] || rm -f -- "$previous"' EXIT
trap 'exit 1' HUP INT TERM

stop_ap() {
    [ -S "$control/$interface" ] || return 0
    reply=$(/sbin/hostapd_cli -p "$control" -i "$interface" terminate)
    [ "$reply" = OK ] || return 1
    for attempt in 1 2 3 4 5; do
        [ ! -S "$control/$interface" ] && return 0
        sleep 1
    done
    echo "The 4C access point did not stop" >&2
    return 1
}

if [ "$mode" = off ]; then
    stop_ap
    rm -f -- "$config"
    exit 0
fi

printf 'ctrl_interface=%s\n' "$control" > "$candidate"
if /sbin/render-mi-4c-ap.sh "$interface" >> "$candidate"; then
    [ "$radio_loaded" = 1 ] || /sbin/load-mi-4c-radio
elif [ "$?" = 3 ]; then
    stop_ap
    rm -f -- "$config"
    exit 0
else
    exit 1
fi

if [ -S "$control/$interface" ] && cmp -s "$config" "$candidate"; then
    exit 0
fi

if [ -f "$config" ]; then
    previous=$(mktemp "$state/previous.XXXXXX")
    cp -- "$config" "$previous"
fi
stop_ap
mv -f -- "$candidate" "$config"
if ! /sbin/hostapd -B "$config"; then
    if [ -n "$previous" ]; then
        mv -f -- "$previous" "$config"
        /sbin/hostapd -B "$config" || echo "Could not restore the previous 4C AP configuration" >&2
    else
        rm -f -- "$config"
    fi
    exit 1
fi
