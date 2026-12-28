#!/bin/sh
# udhcpc callback for the parallel IPv4 WAN probe lease.
# The caller owns a single probe client and stops it before changing WAN ports.
set -f
umask 077
state=/var/run/usb-wan-probe.lease
table=20190
preference=11990

kind=ip
case "${0##*/}" in
    usb-wan-probe-ppp-up|usb-wan-probe-ppp-down)
        [ "${LINKNAME:-}" = usb-wan-probe0 ] || exit 1
        kind=ppp
        interface=${IFNAME:-}
        ip=${IPLOCAL:-}
        router=${IPREMOTE:-}
        case "${0##*/}" in
            *-up) set -- bound ;;
            *-down) set -- deconfig ;;
        esac
        ;;
esac
if [ "${1:-}" = cleanup ]; then
    [ -r "$state" ] || exit 0
    read -r interface _ < "$state" || exit 1
    set -- deconfig
fi

case "${interface:-}" in
    ""|*[!a-zA-Z0-9_.-]*) exit 1 ;;
esac
[ "${#interface}" -lt 16 ] || exit 1

valid_address() {
    printf '%s\n' "$1" | awk -F. '
        NF != 4 { exit 1 }
        $0 == "0.0.0.0" || $1 == 0 || $1 == 127 || $1 >= 224 { exit 1 }
        {
            for (i = 1; i <= 4; i++)
                if ($i !~ /^(0|[1-9][0-9]*)$/ || length($i) > 3 || $i > 255)
                    exit 1
        }'
}

clear_lease() {
    [ -r "$state" ] || return 0
    read -r old_if old_ip old_gw old_kind < "$state" || return 1
    [ "$old_if" = "$interface" ] || return 1
    valid_address "$old_ip" && valid_address "$old_gw" || return 1
    ip -4 rule del pref "$preference" from "$old_ip/32" table "$table" 2>/dev/null || :
    ip -4 route del table "$table" default via "$old_gw" dev "$interface" 2>/dev/null || :
    ip -4 route del table "$table" "$old_gw/32" dev "$interface" 2>/dev/null || :
    if [ "$old_kind" != ppp ]; then
        ip -4 addr del "$old_ip/32" dev "$interface" 2>/dev/null || :
    fi
    rm -f "$state"
}

case "${1:-}" in
    deconfig|nak|leasefail) clear_lease; exit $? ;;
    bound|renew) ;;
    *) exit 0 ;;
esac

# udhcpc can supply several routers. The wired probe uses the first one.
gateway=${router%% *}
if ! valid_address "$ip" || ! valid_address "$gateway" || [ "$ip" = "$gateway" ]; then
    clear_lease
    exit 1
fi

if [ -r "$state" ]; then
    read -r old_if old_ip old_gw old_kind < "$state" || exit 1
    [ "$old_if" = "$interface" ] || exit 1
    if [ "$old_ip" = "$ip" ] && [ "$old_gw" = "$gateway" ]; then
        exit 0
    fi
    clear_lease || exit 1
fi

pending=$(mktemp "$state.XXXXXX") || exit 1
trap 'rm -f "$pending"' EXIT
printf '%s %s %s %s\n' "$interface" "$ip" "$gateway" "$kind" > "$pending" || exit 1

# A /32 installs no connected subnet route in the main table.
remove_address() {
    if [ "$kind" = ip ]; then
        ip -4 addr del "$ip/32" dev "$interface"
    fi
}

if [ "$kind" = ip ]; then
    ip -4 addr add "$ip/32" dev "$interface" || exit 1
fi
if ! ip -4 route add table "$table" "$gateway/32" dev "$interface" scope link src "$ip"; then
    remove_address
    exit 1
fi
if ! ip -4 route add table "$table" default via "$gateway" dev "$interface"; then
    ip -4 route del table "$table" "$gateway/32" dev "$interface"
    remove_address
    exit 1
fi
if ! ip -4 rule add pref "$preference" from "$ip/32" table "$table"; then
    ip -4 route del table "$table" default via "$gateway" dev "$interface"
    ip -4 route del table "$table" "$gateway/32" dev "$interface"
    remove_address
    exit 1
fi
if ! mv -f "$pending" "$state"; then
    ip -4 rule del pref "$preference" from "$ip/32" table "$table"
    ip -4 route del table "$table" default via "$gateway" dev "$interface"
    ip -4 route del table "$table" "$gateway/32" dev "$interface"
    remove_address
    exit 1
fi
