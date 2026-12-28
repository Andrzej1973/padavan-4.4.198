#!/bin/sh
# Apply and verify the Mi Router 4C wired router topology.
set -eu

switch=rt305x
lan_ports='2 4 6t'
wan_ports='1 6t'

# swconfig stages mutations in shared driver state until apply.
lock=/var/run/mi-4c-switch.lock
restore_ports=0

unlock()
{
    if [ "$restore_ports" -eq 1 ]; then
        set_disabled 0 || echo 'Mi Router 4C: could not restore LAN ports' >&2
    fi
    rmdir "$lock"
}

lock_switch()
{
    mkdir "$lock" || {
        echo 'Mi Router 4C: switch configuration is busy' >&2
        exit 1
    }
    trap unlock EXIT
    trap 'exit 1' HUP INT TERM
}

select_port()
{
    case "$1" in
        wan) port=1 ;;
        lan1) port=4 ;;
        lan2) port=2 ;;
        *) exit 2 ;;
    esac
}

if [ "${1:-}" = --set-port-power ]; then
    [ "$#" -eq 3 ] || exit 2
    select_port "$2"
    case "$3" in
        auto) disabled=0 ;;
        off) disabled=1 ;;
        *) exit 2 ;;
    esac
    lock_switch
    swconfig dev "$switch" port "$port" set disable "$disabled"
    swconfig dev "$switch" set apply
    actual=$(swconfig dev "$switch" port "$port" get disable)
    [ "$actual" = "$disabled" ]
    exit
fi

# Read one physical socket through the RT305x driver. Keep unknown
# hardware state distinct from a disconnected cable.
if [ "${1:-}" = --link ] || [ "${1:-}" = --link-exit ]; then
    [ "$#" -eq 2 ] || exit 2
    select_port "$2"
    status=$(swconfig dev "$switch" port "$port" get link)
    case "$status" in
        "port:$port link:up "*) [ "$1" != --link ] || echo up ;;
        "port:$port link:down")
            [ "$1" != --link-exit ] || exit 10
            echo down ;;
        *) exit 1 ;;
    esac
    exit 0
fi
if [ "${1:-}" = --cycle-lan ]; then
    [ "$#" -eq 2 ] || exit 2
    case "$2" in
        router) ports='2 4' ;;
        ap) ports='1 2 4' ;;
        *) exit 2 ;;
    esac

    # Only cycle ports which were enabled. Preserve administratively
    # disabled ports and restore the original state on failure.
    lock_switch
    active=
    for port in $ports; do
        disabled=$(swconfig dev "$switch" port "$port" get disable)
        case "$disabled" in
            0) active="$active $port" ;;
            1) ;;
            *) exit 1 ;;
        esac
    done
    [ -n "$active" ] || exit 0

    set_disabled()
    {
        for port in $active; do
            swconfig dev "$switch" port "$port" set disable "$1" || return 1
        done
        swconfig dev "$switch" set apply || return 1
        for port in $active; do
            [ "$(swconfig dev "$switch" port "$port" get disable)" = "$1" ] || return 1
        done
    }

    restore_ports=1
    set_disabled 1
    sleep 1
    set_disabled 0
    restore_ports=0
    exit 0
fi
[ "$#" -eq 0 ] || exit 2
lock_switch

# Both VLANs tag the CPU port. RT305x has a single tag mode per port.
# The WAN socket must be isolated before Classic brings up LAN and WAN.
swconfig dev "$switch" vlan 1 set ports "$lan_ports"
swconfig dev "$switch" vlan 2 set ports "$wan_ports"
swconfig dev "$switch" port 2 set pvid 1
swconfig dev "$switch" port 4 set pvid 1
swconfig dev "$switch" port 1 set pvid 2
swconfig dev "$switch" set enable_vlan 1
swconfig dev "$switch" set apply

check()
{
    expected=$1
    shift
    actual=$(swconfig dev "$switch" "$@")
    actual=$(printf '%s' "$actual" | sed 's/[[:blank:]]*$//')
    if [ "$actual" != "$expected" ]; then
        printf 'Mi Router 4C switch: %s: expected [%s], read [%s]\n' "$*" "$expected" "$actual" >&2
        return 1
    fi
}

check "$lan_ports" vlan 1 get ports
check "$wan_ports" vlan 2 get ports
check 1 port 2 get pvid
check 1 port 4 get pvid
check 2 port 1 get pvid
check 1 get enable_vlan
