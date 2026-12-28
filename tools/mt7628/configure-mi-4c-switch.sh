#!/bin/sh
# Apply and verify the Mi Router 4C wired router topology.
set -eu

switch=rt305x
lan_ports='2 4 6t'
wan_ports='1 6t'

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
