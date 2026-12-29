#!/bin/sh
# Independent WireGuard server lifecycle. The caller provisions wg2.conf.
set -eu
umask 077

interface=wg2
owner=wr1200js-wireguard-server
config=/etc/storage/wg2.conf

exec 9>/var/run/wg2-server.lock
# The firewall builder needs the settled interface state. A busy
# lifecycle lock must not immediately look like a disabled tunnel.
case "${1:-}" in
    active-ipv4|listen-port|dns-firewall-rules) set_lock_wait=5 ;;
    *) set_lock_wait=0 ;;
esac
while ! flock -x -n 9; do
    if [ "$set_lock_wait" -eq 0 ]; then
        echo "wg2 lifecycle operation already in progress" >&2
        exit 3
    fi
    sleep 1
    set_lock_wait=$((set_lock_wait - 1))
done

owned()
{
    [ "$(cat /sys/class/net/wg2/ifalias 2>/dev/null)" = "$owner" ]
}

valid_address()
{
    printf '%s\n' "$1" | awk -F '[./]' '
        NR != 1 || NF != 5 || $0 !~ /^[0-9]+[.][0-9]+[.][0-9]+[.][0-9]+\/[0-9]+$/ { exit 1 }
        {
            for (i = 1; i <= 5; i++)
                if ($i !~ /^(0|[1-9][0-9]*)$/ || length($i) > 3 || $i > 255)
                    exit 1
            if ($1 < 1 || $1 == 127 || $1 >= 224 || $5 < 1 || $5 > 32)
                exit 1
        }
        END { if (NR != 1) exit 1 }
    '
}

no_address_overlap()
{
    addresses=$(ip -o -4 addr show) || return 1
    routes=$(ip -4 route show table all) || return 1
    printf '%s\n' "$addresses" ROUTES "$routes" | awk -v wanted="$1" -v owned_dev="${2:-}" '
        function number(a) {
            return ((a[1] * 256 + a[2]) * 256 + a[3]) * 256 + a[4]
        }
        BEGIN { split(wanted, target, /[.\/]/); ip = number(target) }
        function conflict(cidr, host_ok,    existing, count, prefix, width) {
            count = split(cidr, existing, /[.\/]/)
            if (host_ok && count == 4)
                existing[5] = 32
            else if (count != 5)
                return 1
            prefix = existing[5] < target[5] ? existing[5] : target[5]
            width = 2 ^ (32 - prefix)
            return int(ip / width) == int(number(existing) / width)
        }
        $0 == "ROUTES" { in_routes = 1; next }
        !in_routes && $3 == "inet" && $2 != owned_dev && conflict($4, 0) { exit 1 }
        in_routes && NF {
            dest = $1
            if ($1 ~ /^(unicast|local|broadcast|multicast|throw|unreachable|prohibit|blackhole|nat|anycast)$/)
                dest = $2
            if (owned_dev != "" && $0 !~ /[[:space:]]nexthop[[:space:]]/) {
                dev = proto = ""
                for (i = 1; i < NF; i++) {
                    if ($i == "dev") dev = $(i+1)
                    if ($i == "proto") proto = $(i+1)
                }
                if (dev == owned_dev && proto == "kernel") next
            }
            if (dest != "default" && conflict(dest, 1))
                exit 1
        }
    '
}

read_config_port()
{
    [ -f "$config" ] && [ ! -L "$config" ] || return 1
    [ "$(stat -c '%a:%u' "$config")" = 600:0 ] || return 1
    port=$(awk '
        {
            sub(/#.*/, "")
            gsub(/[[:space:]]/, "")
            $0 = tolower($0)
        }
        /^\[/ { in_interface = ($0 == "[interface]") }
        in_interface && /^listenport=/ {
            sub(/^[^=]*=[[:space:]]*/, "")
            sub(/[[:space:]]*$/, "")
            if (++count != 1 || $0 !~ /^[1-9][0-9]*$/ || length($0) > 5 || $0 > 65535) {
                port = 0
                exit 1
            }
            port = $0
        }
        END { if (count != 1 || !port) exit 1; print port }
    ' "$config") || return 1
    config_port=$port
    requested=$(nvram get wg2_port) || requested=
    port=${1:-${requested:-$config_port}}
    case "$port" in ''|0*|*[!0-9]*) return 1 ;; esac
    [ "${#port}" -le 5 ] && [ "$port" -le 65535 ]
}

port_distinct_from_wg1()
{
    wg1_port=$(nvram get vpns_wg_port) || return 1
    wg1_port=${wg1_port:-51820}
    case "$wg1_port" in *[!0-9]*) return 1 ;; esac
    # Compare legacy zero-padded values as decimal ports.
    wg1_port=${wg1_port#"${wg1_port%%[!0]*}"}
    wg1_port=${wg1_port:-0}
    [ "${#wg1_port}" -le 5 ] && [ "$wg1_port" -le 65535 ] &&
        [ "$wg1_port" -ne "$port" ]
}

available_port()
{
    sockets=$(netstat -lnu) || return 1
    printf '%s\n' "$sockets" | awk -v port="$port" '
        $1 ~ /^udp/ && $4 ~ (":" port "$") { exit 1 }
    '
}

active()
{
    owned || return 1
    flags=$(cat /sys/class/net/wg2/flags) || return 1
    case "$flags" in 0x[0-9a-fA-F]*) ;; *) return 1 ;; esac
    case "${flags#0x}" in *[!0-9a-fA-F]*) return 1 ;; esac
    [ "$((flags & 1))" -eq 1 ] || return 1
    port=$(/usr/bin/wg-standard show "$interface" listen-port) || return 1
    case "$port" in ''|*[!0-9]*) return 1 ;; esac
    [ "${#port}" -le 5 ] && [ "$port" -gt 0 ] && [ "$port" -le 65535 ]
}

list_peers()
{
    awk -v server="${1:-}" -v names="${3:-0}" '
        function number(a) {
            return ((a[1] * 256 + a[2]) * 256 + a[3]) * 256 + a[4]
        }
        BEGIN {
            if (server != "") {
                split(server, a, /[.\/]/)
                server_ip = number(a)
                width = 2 ^ (32 - a[5])
                network = int(server_ip / width) * width
            }
        }
        function valid_host(cidr,    fields, i, ip) {
            split(cidr, fields, /[.\/]/)
            for (i = 1; i <= 4; i++)
                if (fields[i] !~ /^(0|[1-9][0-9]*)$/ || length(fields[i]) > 3 || fields[i] > 255)
                    return 0
            ip = number(fields)
            return server == "" || (ip != server_ip && ip >= network &&
                ip < network + width &&
                (width <= 2 || (ip != network && ip != network + width - 1)))
        }
        function collect() {
            if (!in_peer) return
            if (length(key) != 44 || key !~ /^[A-Za-z0-9+\/]+=$/ ||
                address !~ /^[0-9]+[.][0-9]+[.][0-9]+[.][0-9]+\/32$/ ||
                !valid_host(address) || seen_key[key]++ || seen_address[address]++) {
                invalid = 1
                return
            }
            peers[++count] = address "\t" key
            if (names == 1 && name != "") peers[count] = peers[count] "\t" name
        }
        in_peer && /^# Padavan WG2 name: / {
            candidate = substr($0, length("# Padavan WG2 name: ") + 1)
            if (length(candidate) <= 32 && candidate !~ /[^A-Za-z0-9_. -]/)
                name = candidate
        }
        {
            sub(/#.*/, "")
            gsub(/[[:space:]]/, "")
        }
        /^\[/ {
            collect()
            in_peer = tolower($0) == "[peer]"
            key = address = name = ""
            next
        }
        in_peer && tolower($0) ~ /^publickey=/ {
            if (key != "") invalid = 1
            key = substr($0, index($0, "=")+1)
        }
        in_peer && tolower($0) ~ /^allowedips=/ {
            if (address != "") invalid = 1
            address = substr($0, index($0, "=")+1)
        }
        END {
            collect()
            if (invalid) exit 1
            for (i = 1; i <= count; i++) print peers[i]
        }
    ' "${2:-$config}"
}

server_public_key()
{
    private_key=$(awk '
        {
            sub(/#.*/, "")
            gsub(/[[:space:]]/, "")
        }
        /^\[/ { in_interface = (tolower($0) == "[interface]") }
        in_interface && tolower($0) ~ /^privatekey=/ {
            sub(/^[^=]*=/, "")
            count++
            if (length($0) != 44 || $0 !~ /^[A-Za-z0-9+\/]+=$/) invalid = 1
            key = $0
        }
        END {
            if (count != 1 || invalid) exit 1
            print key
        }
    ' "$config") || exit 1
    printf '%s\n' "$private_key" | /usr/bin/wg-standard pubkey
}

validate_profile()
{
    valid_address "$1" || exit 2
    read_config_port "${2:-}" || exit 1
    port_distinct_from_wg1 || exit 1
    list_peers "$1" >/dev/null || exit 1
    if [ -e /sys/class/net/wg2 ]; then
        owned || exit 1
        no_address_overlap "$1" "$interface" || exit 1
        requested_port=$port
        if active && [ "$port" = "$requested_port" ]; then
            return 0
        fi
        port=$requested_port
    else
        no_address_overlap "$1" || exit 1
    fi
    available_port
}

start_server()
{
    valid_address "$1" || exit 2
    # Refuse foreign interfaces. Never take ownership by name alone.
    [ ! -e /sys/class/net/wg2 ] || exit 1
    read_config_port || exit 1
    port_distinct_from_wg1 || exit 1
    list_peers "$1" >/dev/null || exit 1
    no_address_overlap "$1" || {
        echo "wg2 IPv4 subnet overlaps another interface or address lookup failed" >&2
        exit 1
    }
    available_port || {
        echo "wg2 UDP port unavailable or ListenPort invalid" >&2
        exit 1
    }
    ip link add dev "$interface" type wireguard || exit 1
    trap 'ip link del dev "$interface" || echo "wg2 cleanup failed" >&2' EXIT
    ip link set dev "$interface" alias "$owner" || exit 1
    /usr/bin/wg-standard setconf "$interface" "$config" || exit 1
    if [ "$port" != "$config_port" ]; then
        /usr/bin/wg-standard set "$interface" listen-port "$port" || exit 1
    fi
    mtu=$(nvram get wg2_mtu) || mtu=
    mtu=${mtu:-1420}
    case "$mtu" in 1[0-3][0-9][0-9]|14[01][0-9]|1420) ;; *) exit 1 ;; esac
    ip link set dev "$interface" mtu "$mtu" || exit 1
    ip -4 addr add "$1" dev "$interface" || exit 1
    ip link set dev "$interface" up || exit 1
    expected_port=$port
    assigned=$(ip -o -4 addr show dev "$interface") || exit 1
    if ! active || [ "$port" != "$expected_port" ] ||
       ! printf '%s\n' "$assigned" | awk -v cidr="$1" '$3 == "inet" && $4 == cidr { found=1 } END { exit !found }'; then
        echo "wg2 startup verification failed" >&2
        exit 1
    fi
    trap - EXIT
}

stop_server()
{
    [ -e /sys/class/net/wg2 ] || return 0
    owned || return 1
    ip link del dev "$interface" || return 1
    if [ -e /sys/class/net/wg2 ]; then
        echo "wg2 interface still present after stop" >&2
        return 1
    fi
}

active_ipv4()
{
    addresses=$(ip -o -4 addr show dev "$interface") || return 1
    cidr=$(printf '%s\n' "$addresses" | awk '
        $3 == "inet" { cidr=$4; count++ }
        END { if (count != 1) exit 1; print cidr }
    ') || return 1
    valid_address "$cidr" || return 1
    printf '%s\n' "$cidr"
}

dns_firewall_rules()
{
    local proto
    [ "$(nvram get wg2_router_dns)" = 1 ] || return 0
    for proto in udp tcp; do
        printf -- '-A WR_WG2_INPUT -i wg2 -d %s/32 -p %s --dport 53 -j ACCEPT\n' "${1%/*}" "$proto"
    done
}

refresh_firewall()
{
    local access internet=0 web_proto web_port web_key
    access=$(nvram get wg2_access) || access=
    case "$access" in
        internet|full) [ "$(nvram get wan_nat_x)" != 1 ] || internet=1 ;;
    esac
    if [ -e /sys/class/net/wg2 ]; then
        active || return 1
        source_cidr=$(active_ipv4) || return 1
    else
        port=
    fi
    {
        printf '%s\n' '*nat' '-F WR_WG2_DMZ' '-F WR_WG2_SNAT'
        if [ -n "$port" ]; then
            printf -- '-A WR_WG2_DMZ -p udp --dport %s -j ACCEPT\n' "$port"
            if [ "$internet" = 1 ]; then
                printf -- '-A WR_WG2_SNAT -s %s -j MASQUERADE\n' "$source_cidr"
            fi
        fi
        printf '%s\n' COMMIT '*filter' '-F WR_WG2_INPUT' '-F WR_WG2_FORWARD' '-F WR_WG2_LAN'
        if [ -n "$port" ]; then
            printf -- '-A WR_WG2_INPUT -p udp --dport %s -j ACCEPT\n' "$port"
            printf '%s\n' '-A WR_WG2_INPUT -i wg2 -p icmp --icmp-type echo-request -j ACCEPT'
            dns_firewall_rules "$source_cidr"
        fi
        if [ -n "$port" ] && [ "$internet" = 1 ]; then
            printf '%s\n' '-A WR_WG2_FORWARD -i wg2 -m conntrack --ctstate NEW -j ACCEPT'
        else
            printf '%s\n' '-A WR_WG2_FORWARD -j DROP'
        fi
        if [ -n "$port" ] && { [ "$access" = full ] || [ "$access" = lan ]; }; then
            printf '%s\n' '-A WR_WG2_LAN -j ACCEPT'
            web_proto=$(nvram get http_proto)
            for web_key in http_lanport https_lport; do
                case "$web_proto:$web_key" in
                    0:http_lanport|1:https_lport|2:*) ;;
                    *) continue ;;
                esac
                web_port=$(nvram get "$web_key")
                case "$web_port" in ''|0*|*[!0-9]*) continue ;; esac
                if [ "${#web_port}" -le 5 ] && [ "$web_port" -le 65535 ]; then
                    printf -- '-A WR_WG2_INPUT -i wg2 -p tcp --dport %s -j ACCEPT\n' "$web_port"
                fi
            done
            case "$(nvram get sshd_enable || true)" in
                1|2) printf '%s\n' '-A WR_WG2_INPUT -i wg2 -p tcp --dport 22 -j ACCEPT' ;;
            esac
        fi
        printf '%s\n' '-A WR_WG2_LAN -j DROP'
        printf '%s\n' COMMIT
    } | iptables-restore -n
}

valid_client_dns()
{
    [ "${#1}" -le 66 ] || return 1
    [ -n "$1" ] || return 0
    printf '%s\n' "$1" | awk -F ',' '
        NR != 1 || NF > 4 { exit 1 }
        {
            for (i = 1; i <= NF; i++) {
                gsub(/^ +| +$/, "", $i)
                if (split($i, a, /\./) != 4) exit 1
                for (j = 1; j <= 4; j++)
                    if (a[j] !~ /^(0|[1-9][0-9]*)$/ || length(a[j]) > 3 || a[j] > 255) exit 1
                if (a[1] == 0 || a[1] == 127 || a[1] >= 224) exit 1
            }
        }
    '
}

# Settings are supplied in the same order as the NVRAM keys below.
set_server_settings()
{
    local key failed=0
    for key in wg2_enable wg2_address wg2_port wg2_mtu wg2_endpoint wg2_access wg2_client_dns wg2_router_dns; do
        nvram set-checked "$key=$1" || failed=1
        shift
    done
    return "$failed"
}

apply_settings()
{
    local enabled="$1" address="$2" new_port="$3" new_mtu="$4"
    local endpoint="$5" access="$6" dns="${7:-}"
    local router_dns="${8:-}" old_router_dns
    local old_enabled old_address old_port old_mtu old_endpoint old_access old_dns
    local was_active=0 commit_attempted=0 restore_failed=0
    local save_policy

    save_policy=$(nvram get nvram_manual) || return 1
    case "$save_policy" in 0|1) ;; *) return 1 ;; esac

    case "$enabled:$access" in 0:internet|0:full|0:lan|0:none|1:internet|1:full|1:lan|1:none) ;; *) return 2 ;; esac
    case "$new_mtu" in 1[0-3][0-9][0-9]|14[01][0-9]|1420) ;; *) return 2 ;; esac
    case "$new_port" in "" ) ;; 0*|*[!0-9]*) return 2 ;; esac
    [ "${#new_port}" -le 5 ] && [ "${new_port:-1}" -le 65535 ] || return 2
    case "$endpoint" in *[!A-Za-z0-9.-]*) return 2 ;; esac
    [ "${#endpoint}" -le 253 ] || return 2
    valid_client_dns "$dns" || return 2
    if [ "$enabled" = 1 ]; then
        (validate_profile "$address" "$new_port") || return 2
    fi

    old_enabled=$(nvram get wg2_enable) || return 1
    old_address=$(nvram get wg2_address) || return 1
    old_port=$(nvram get wg2_port) || return 1
    old_mtu=$(nvram get wg2_mtu) || return 1
    old_endpoint=$(nvram get wg2_endpoint) || return 1
    old_access=$(nvram get wg2_access) || return 1
    old_dns=$(nvram get wg2_client_dns) || return 1
    old_router_dns=$(nvram get wg2_router_dns) || return 1
    [ "$#" -ge 7 ] || dns=$old_dns
    [ "$#" -ge 8 ] || router_dns=${old_router_dns:-0}
    case "$router_dns" in 0|1) ;; *) return 2 ;; esac
    if [ -e /sys/class/net/wg2 ]; then
        active || return 1
        actual_port=$port
        actual_address=$(active_ipv4) || return 1
        # Refuse replacement when the old running profile cannot be restored.
        [ "$actual_address" = "$old_address" ] || return 1
        read_config_port && [ "$actual_port" = "$port" ] || return 1
        was_active=1
    fi
    if [ "$enabled" = 0 ]; then
        address=$old_address
        new_port=$old_port
    fi
    stop_server || return 1

    if set_server_settings "$enabled" "$address" "$new_port" "$new_mtu" "$endpoint" "$access" "$dns" "$router_dns" &&
       { [ "$enabled" = 0 ] || (start_server "$address"); } &&
       (refresh_firewall); then
        if [ "$save_policy" = 1 ]; then
            return 0
        fi
        if [ "$(nvram get nvram_manual)" = 0 ]; then
            commit_attempted=1
            if nvram commit-checked; then
                return 0
            fi
        fi
    fi

    stop_server || restore_failed=1
    set_server_settings "$old_enabled" "$old_address" "$old_port" "$old_mtu" "$old_endpoint" "$old_access" "$old_dns" "$old_router_dns" ||
        restore_failed=1
    if [ "$was_active" = 1 ] && [ "$restore_failed" = 0 ]; then
        (start_server "$old_address") || restore_failed=1
    fi
    (refresh_firewall) || restore_failed=1
    if [ "$commit_attempted" = 1 ]; then
        nvram commit-checked || restore_failed=1
    fi
    [ "$restore_failed" = 0 ] && return 4
    echo "wg2: could not fully restore the previous settings or interface" >&2
    return 5
}

case "${1:-}" in
    apply-settings)
        [ "$#" -ge 7 ] && [ "$#" -le 9 ] || exit 2
        shift
        apply_settings "$@"
        ;;
    start-managed|apply)
        if [ "$1" = start-managed ]; then
            [ "$#" -eq 2 ] || exit 2
            [ ! -e /sys/class/net/wg2 ] || exit 1
            set -- apply 1 "$2"
        fi
        [ "$#" -eq 3 ] || exit 2
        case "$2" in
            1) validate_profile "$3" ;;
            0) ;;
            *) exit 2 ;;
        esac
        stop_server
        # Both the replacement and cleanup retain the original lifecycle lock.
        trap '
            result=$?
            if ! refresh_firewall; then
                echo "wg2 firewall refresh failed" >&2
                if [ "$result" -eq 0 ] && [ "$2" = 1 ]; then
                    if stop_server; then
                        refresh_firewall || echo "wg2 firewall cleanup failed" >&2
                    else
                        echo "wg2 interface cleanup failed" >&2
                    fi
                fi
                exit 1
            fi
            exit "$result"
        ' EXIT
        if [ "$2" = 1 ]; then
            (start_server "$3")
        fi
        ;;
    init)
        [ "$#" -eq 2 ] || exit 2
        port=$2
        case "$port" in ''|0*|*[!0-9]*) exit 2 ;; esac
        [ "${#port}" -le 5 ] && [ "$port" -le 65535 ] || exit 2
        [ ! -e "$config" ] && [ ! -L "$config" ] || exit 1
        port_distinct_from_wg1 && available_port || exit 1
        private_key=$(/usr/bin/wg-standard genkey) || exit 1
        case "$private_key" in
            *=) key_body=${private_key%=} ;;
            *) exit 1 ;;
        esac
        [ "${#key_body}" -eq 43 ] || exit 1
        case "$key_body" in *[!A-Za-z0-9+/]*) exit 1 ;; esac
        temporary=$(mktemp "${config}.XXXXXX") || exit 1
        trap 'rm -f -- "$temporary"' EXIT
        printf '[Interface]\nPrivateKey=%s\nListenPort=%s\n' "$private_key" "$port" > "$temporary"
        # Linking is atomic and fails if another writer already provisioned the file.
        ln "$temporary" "$config"
        ;;
    rotate-key)
        [ "$#" -eq 1 ] || exit 2
        [ ! -e /sys/class/net/wg2 ] || exit 1
        read_config_port || exit 1
        private_key=$(/usr/bin/wg-standard genkey) || exit 1
        case "$private_key" in *=) key_body=${private_key%=} ;; *) exit 1 ;; esac
        [ "${#key_body}" -eq 43 ] || exit 1
        case "$key_body" in *[!A-Za-z0-9+/]*) exit 1 ;; esac
        temporary=$(mktemp "${config}.XXXXXX") || exit 1
        previous=
        trap 'rm -f -- "$temporary"; if [ -n "$previous" ]; then rm -f -- "$previous"; fi' EXIT
        previous=$(mktemp /var/run/wg2-key-previous.XXXXXX) || exit 1
        cat "$config" > "$previous" || exit 1
        printf '%s\n' "$private_key" | awk '
            NR == 1 { key = $0; next }
            /^[[:space:]]*\[/ {
                section = $0
                gsub(/[[:space:]]/, "", section)
                iface = (tolower(section) == "[interface]")
            }
            iface && tolower($0) ~ /^[[:space:]]*privatekey[[:space:]]*=/ {
                print "PrivateKey=" key
                count++
                next
            }
            { print }
            END { if (count != 1) exit 1 }
        ' - "$config" > "$temporary" || exit 1
        mv -f -- "$temporary" "$config" || exit 1
        if ! /sbin/mtd_storage.sh save; then
            temporary=$(mktemp "${config}.XXXXXX") || exit 1
            cat "$previous" > "$temporary" && mv -f -- "$temporary" "$config" || exit 1
            exit 1
        fi
        ;;
    add-peer|edit-peer|generate-peer)
        if [ "$1" = edit-peer ]; then
            [ "$#" -eq 6 ] || exit 2
            target=$6
            [ "${#target}" -eq 44 ] || exit 2
            case "$target" in *=) ;; *) exit 2 ;; esac
            case "${target%=}" in *[!A-Za-z0-9+/]*) exit 2 ;; esac
        else
            [ "$#" -eq 4 ] || [ "$#" -eq 5 ] || exit 2
            target=
        fi
        valid_address "$2" && valid_address "$3/32" || exit 2
        client_private=
        if [ "$1" = generate-peer ]; then
            client_private=$(/usr/bin/wg-standard genkey) || exit 1
            client_public=$(printf '%s\n' "$client_private" | /usr/bin/wg-standard pubkey) || exit 1
            set -- "$1" "$2" "$3" "$client_public" "${5:-}"
        fi
        case "$4" in *=) key_body=${4%=} ;; *) exit 2 ;; esac
        [ "${#key_body}" -eq 43 ] || exit 2
        case "$key_body" in *[!A-Za-z0-9+/]*) exit 2 ;; esac
        name=${5:-}
        [ "${#name}" -le 32 ] || exit 2
        case "$name" in *[!A-Za-z0-9_.\ -]*) exit 2 ;; esac
        read_config_port || exit 1
        list_peers "$2" >/dev/null || exit 1
        temporary=$(mktemp "${config}.XXXXXX") || exit 1
        trap 'rm -f -- "$temporary"' EXIT
        printf '%s\n' "$client_private" | awk -v target="$target" -v pub="$4" -v ip="$3/32" -v name="$name" '
            BEGIN { if ((getline managed < "/dev/stdin") != 1) exit 1 }
            function flush(    i) {
                if (matched) {
                    edited++
                    for (i = 1; i <= count; i++) {
                        if (i == key_line) print "PublicKey=" pub
                        else if (i == ip_line) print "AllowedIPs=" ip
                        else if (lines[i] !~ /^# Padavan WG2 name: / &&
                                 (pub == target || lines[i] !~ /^# Padavan WG2 client key: /)) print lines[i]
                    }
                    if (name != "") print "# Padavan WG2 name: " name
                } else {
                    for (i = 1; i <= count; i++) print lines[i]
                }
                count = matched = key_line = ip_line = 0
            }
            {
                line = $0
                sub(/#.*/, "", line)
                gsub(/[[:space:]]/, "", line)
                if (line ~ /^\[/) {
                    flush()
                    in_peer = tolower(line) == "[peer]"
                }
                lines[++count] = $0
                if (in_peer && tolower(line) ~ /^publickey=/) {
                    key_line = count
                    matched = substr(line, index(line, "=") + 1) == target
                }
                if (in_peer && tolower(line) ~ /^allowedips=/) ip_line = count
            }
            END {
                flush()
                if (target != "" && edited != 1) exit 1
                if (target == "") {
                    print "\n[Peer]\nPublicKey=" pub "\nAllowedIPs=" ip
                    if (managed != "") print "# Padavan WG2 client key: " managed
                    if (name != "") print "# Padavan WG2 name: " name
                }
            }
        ' "$config" > "$temporary" || exit 1
        list_peers "$2" "$temporary" >/dev/null || exit 1
        mv -f "$temporary" "$config"
        ;;
    remove-peer)
        [ "$#" -eq 2 ] || exit 2
        [ "${#2}" -eq 44 ] || exit 2
        case "$2" in
            *=) key_body=${2%=} ;;
            *) exit 2 ;;
        esac
        case "$key_body" in *[!A-Za-z0-9+/]*) exit 2 ;; esac
        read_config_port || exit 1
        list_peers >/dev/null || exit 1
        temporary=$(mktemp "${config}.XXXXXX") || exit 1
        trap 'rm -f -- "$temporary"' EXIT
        awk -v target="$2" '
            function flush() {
                if (matched) removed++
                else printf "%s", block
                block = ""
                matched = 0
            }
            {
                line = $0
                sub(/#.*/, "", line)
                gsub(/[[:space:]]/, "", line)
                if (line ~ /^\[/) {
                    flush()
                    in_peer = tolower(line) == "[peer]"
                }
                if (in_peer && tolower(line) ~ /^publickey=/ &&
                    substr(line, index(line, "=")+1) == target)
                    matched = 1
                block = block $0 "\n"
            }
            END {
                flush()
                if (removed != 1) exit 1
            }
        ' "$config" > "$temporary" || exit 1
        mv -f "$temporary" "$config"
        ;;
    list-peers|list-peer-accounts)
        [ "$#" -eq 1 ] || exit 2
        read_config_port || exit 1
        if [ "$1" = list-peer-accounts ]; then list_peers "" "$config" 1; else list_peers; fi
        ;;
    peer-export-key)
        [ "$#" -eq 2 ] || exit 2
        read_config_port || exit 1
        list_peers >/dev/null || exit 1
        client_private=$(awk -v target="$2" '
            function finish() { if (peer && public == target && count == 1) print private }
            /^\[/ { finish(); peer = $0 == "[Peer]"; public = private = ""; count = 0 }
            peer && /^PublicKey=/ { public = substr($0, 11) }
            peer && /^# Padavan WG2 client key: / { private = substr($0, length("# Padavan WG2 client key: ") + 1); count++ }
            END { finish() }
        ' "$config") || exit 1
        [ "${#client_private}" -eq 44 ] || exit 1
        derived=$(printf '%s\n' "$client_private" | /usr/bin/wg-standard pubkey) || exit 1
        [ "$derived" = "$2" ] || exit 1
        printf '%s\n' "$client_private"
        ;;
    peer-export-info)
        [ "$#" -eq 3 ] || exit 2
        valid_address "$2" || exit 2
        [ "${#3}" -eq 44 ] || exit 2
        read_config_port || exit 1
        peers=$(list_peers "$2") || exit 1
        address=$(printf '%s\n' "$peers" | awk -v key="$3" '
            $2 == key { address = $1; matches++ }
            END { if (matches != 1) exit 1; print address }
        ') || exit 1
        public_key=$(server_public_key) || exit 1
        printf '%s\t%s\t%s\t%s/32\n' "$address" "$public_key" "$port" "${2%/*}"
        ;;
    public-key)
        [ "$#" -eq 1 ] || exit 2
        read_config_port || exit 1
        server_public_key
        ;;
    validate)
        [ "$#" -eq 2 ] || [ "$#" -eq 3 ] || exit 2
        validate_profile "$2" "${3:-}"
        ;;
    start)
        [ "$#" -eq 2 ] || exit 2
        start_server "$2"
        ;;
    stop)
        stop_server
        ;;
    status)
        # Exit 4 means absent; other failures leave the state unverified.
        [ -d /sys/class/net ] || exit 1
        [ -e /sys/class/net/wg2 ] || exit 4
        active
        ;;
    refresh-firewall)
        [ "$#" -eq 1 ] || exit 2
        refresh_firewall
        ;;
    active-ipv4)
        [ "$#" -eq 1 ] || exit 2
        active || exit 1
        active_ipv4
        ;;
    dns-firewall-rules)
        [ "$#" -eq 1 ] || exit 2
        active || exit 1
        cidr=$(active_ipv4) || exit 1
        dns_firewall_rules "$cidr"
        ;;
    configured-port)
        [ "$#" -eq 1 ] || exit 2
        read_config_port || exit 1
        printf '%s\n' "$port"
        ;;
    listen-port)
        [ "$#" -eq 1 ] || exit 2
        active || exit 1
        printf '%s\n' "$port"
        ;;
    peer-handshakes)
        [ "$#" -eq 1 ] || exit 2
        active || exit 1
        rows=$(/usr/bin/wg-standard show "$interface" latest-handshakes) || exit 1
        printf '%s\n' "$rows" | awk '
            NF == 0 { next }
            NF != 2 || length($1) != 44 || $1 !~ /^[A-Za-z0-9+\/]+=$/ ||
                $2 !~ /^[0-9]+$/ { exit 1 }
            { print $1 "\t" $2 }
        '
        ;;
    handshakes)
        active || exit 1
        rows=$(/usr/bin/wg-standard show "$interface" latest-handshakes) || exit 1
        printf '%s\n' "$rows" | awk '
            NF == 0 { next }
            NF != 2 || $2 !~ /^[0-9]+$/ { invalid = 1; next }
            { peers++; if ($2 > latest) latest = $2 }
            END {
                if (invalid) exit 1
                printf "peers=%d\nlatest_handshake=%s\n", peers, latest ? latest : "0"
            }
        '
        ;;
    *)
        echo "usage: $0 init <udp-port> | start <ipv4/prefix> | start-managed <ipv4/prefix> | apply <0|1> <ipv4/prefix> | apply-settings <0|1> <ipv4/prefix> <port> <mtu> <endpoint> <access> | validate <ipv4/prefix> | add-peer <server-cidr> <peer-ip> <public-key> | remove-peer <public-key> | list-peers | peer-export-info <server-cidr> <public-key> | public-key | stop | status | refresh-firewall | configured-port | listen-port | handshakes" >&2
        exit 2
        ;;
esac
