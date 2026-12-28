param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet(
        'identity',
        'reboot-capability',
        'reboot-log',
        'wg2-ssh',
        'vpn-runtime',
        'vpn-routing-policy',
        'webui-listener',
        'dns-service-ownership',
        'diagnostic-inventory',
        'storage-write-log',
        'hardware-watchdog',
        'uptime',
        'mtd',
        'firmware-readback-1672',
        'pci',
        'pci-config',
        'pci-topology',
        'pci-dump-tools',
        'busybox-version',
        'busybox-image',
        'interfaces',
        'modules',
        'radio-ownership',
        'wifi-commands',
        'wifi-associations',
        'wifi-stats',
        'wifi2-stats',
        'wifi2-start-log',
        'band-steering-state',
        'wifi2-state',
        'wifi2-bridges',
        'wifi2-build-fingerprint',
        'wifi-show',
        'iot-baseline',
        'iot-runtime-state',
        'iot-client-evidence',
        'iot-activation-log',
        'iot-config-diagnostics',
        'iot-filter-snapshot',
        'rc-pid1-state',
        'log-noise',
        'syslog-tail',
        'temperature-paths',
        'txbf-log'
    )]
    [string] $Check,
    [switch] $ViaWg2
)

$ErrorActionPreference = 'Stop'
$sshExe = Join-Path $env:WINDIR 'System32\OpenSSH\ssh.exe'
$identityFile = Join-Path $env:USERPROFILE '.ssh\id_ed25519'
$denyBin = Join-Path $env:USERPROFILE '.sbx-denybin'

# WSL-launched PowerShell can inherit PATHEXT=.CPL and omit OpenSSH from
# PATH. Restore executable discovery for this process before checking the
# resolved command below. Existing deny-bin and alternate-command checks apply.
if (-not (($env:PATHEXT -split ';') -contains '.EXE')) {
    $env:PATHEXT = $env:PATHEXT + ';.EXE'
}
if (-not (Get-Command ssh -ErrorAction SilentlyContinue)) {
    $env:PATH = $env:PATH + ';' + (Split-Path -Parent $sshExe)
}

$resolvedSsh = Get-Command ssh -All -ErrorAction SilentlyContinue |
    Select-Object -First 1
if ($resolvedSsh -and $resolvedSsh.Source -and
    $resolvedSsh.Source.StartsWith($denyBin, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Codex deny-bin is first in PATH. This helper will not bypass it; run this script from a normal Windows PowerShell session.'
}

if (-not (Test-Path -LiteralPath $sshExe -PathType Leaf)) {
    throw "Windows OpenSSH was not found at the expected system path: $sshExe"
}
if (-not $resolvedSsh -or -not $resolvedSsh.Source -or
    -not [string]::Equals($resolvedSsh.Source, $sshExe, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'The normal ssh command does not resolve to Windows OpenSSH. This helper will not select another executable.'
}

if (-not (Test-Path -LiteralPath $identityFile -PathType Leaf)) {
    throw "The configured router identity file is missing: $identityFile. Key contents are never read or displayed."
}

$remoteCommands = @{
    'reboot-log' = 'date; uptime; cat /proc/sys/kernel/random/boot_id; head -n 3 /tmp/syslog.log; grep -ai -e reboot -e shutdown -e halt -e SIGTERM -e acknowledgement -e retained -e ntp /tmp/syslog.log | tail -n 45'
    'wg2-ssh' = 'set -- $SSH_CLIENT; echo WG2_SSH_SOURCE=${1:-unknown}; uname -r; uptime'
    'storage-write-log' = @'
grep -ai 'Storage save:' /tmp/syslog.log | tail -n 60
'@
    'hardware-watchdog' = @'
echo WATCHDOG_SYSFS
for node in /sys/class/watchdog/watchdog[0-9]*; do
    [ -d "$node" ] || continue
    for field in identity state timeout timeleft bootstatus; do
        value=$(cat "$node/$field" 2>/dev/null) || value=unavailable
        printf '%s/%s=%s\n' "$node" "$field" "$value"
    done
done
echo WATCHDOG_OPEN_DESCRIPTORS
found=0
for fd in /proc/[0-9]*/fd/*; do
    case "$(readlink "$fd" 2>/dev/null)" in
        /dev/watchdog|/dev/watchdog[0-9]*)
            printf '%s\n' "$fd"
            found=1
            ;;
    esac
done
[ "$found" -eq 1 ] || echo none_visible
'@
    'dns-service-ownership' = @'
echo DNS_PROCESSES
for name in dnsmasq stubby https_dns_proxy smartdns unbound; do
    printf '%s: ' "$name"
    pidof "$name" || echo absent
done
echo DNS_LISTENERS
netstat -lnp 2>/dev/null | awk '$1 ~ /^(tcp|udp)/ && $4 ~ /:(53|5453|5053)$/'
echo DNSMASQ_DHCP4_LISTENERS
netstat -lnp 2>/dev/null | awk '$1 == "udp" && $4 ~ /:(67|1067)$/ && $NF ~ /^[0-9]+\/dnsmasq$/'
echo DNSMASQ_MAIN_CONFIG
if [ -r /etc/dnsmasq.conf ]; then
    awk '
        /^[[:space:]]*interface[[:space:]]*=/ {interfaces++}
        /^[[:space:]]*conf-(file|dir|script)[[:space:]]*=/ {includes++}
        END {printf "interface_directives=%d\ninclude_directives=%d\n", interfaces, includes}
    ' /etc/dnsmasq.conf
fi
echo DNSMASQ_CHAIN
for file in /etc/dnsmasq.conf /tmp/dnsmasq.servers /var/run/wrvpn.servers; do
    [ -r "$file" ] || continue
    echo "$file"
    grep -E '^(no-resolv$|servers-file=|server=(127[.]|::1))' "$file" || :
done
'@
    'vpn-routing-policy' = @'
echo VPN_ADDRESSES
for dev in wg1 wg2; do
    ip -4 addr show dev "$dev" 2>/dev/null || :
done
echo VPN_ROUTES
ip -4 route show table all | grep -E ' dev wg[12]([[:space:]]|$)' || :
echo VPN_POLICY_RULES
ip -4 rule show
echo VPN_FIREWALL
iptables -S | grep -Ei '([[:space:]-]wg[12]([[:space:]]|$)|INPUT|FORWARD|51821)' || :
'@
    'webui-listener' = @'
echo HTTPD_PROCESS
pidof httpd || :
ps w | grep '[h]ttpd' || :
echo HTTPD_WAIT_STATE
for pid in $(pidof httpd); do
    printf 'pid=%s state=' "$pid"
    awk '/^State:/ {print $2}' "/proc/$pid/status" 2>/dev/null || :
    printf 'wchan='
    cat "/proc/$pid/wchan" 2>/dev/null || :
    printf '\n'
    echo kernel_stack
    cat "/proc/$pid/stack" 2>&1 || :
done
echo WEB_KERNEL_ERRORS
grep -aEi 'blocked for more than|httpd.*(blocked|hung)|squashfs|jffs2|mtd.*(error|fail)|I/O error|page.*(error|fail)' /tmp/syslog.log | tail -n 60 || :
echo WEB_LISTENERS
netstat -lnp 2>/dev/null | awk '$1 == "tcp" && $4 ~ /:(80|443|8080|8443)$/'
echo WEB_CONNECTIONS
netstat -antp 2>/dev/null | awk '$4 ~ /:80$/ || $5 ~ /:80$/' | tail -n 25
echo WEB_CONNECTION_STATES
netstat -ant 2>/dev/null | awk '$4 ~ /:80$/ {count[$6]++} END {for (state in count) printf "%s=%d\n",state,count[state]}'
echo WEB_PORT_SETTINGS
for key in http_proto http_lanport http_wanport; do
    value=$(nvram get "$key")
    printf '%s=%s\n' "$key" "${value:-unset}"
done
echo WEB_FIREWALL_COUNTERS
iptables -L INPUT -vn --line-numbers | head -n 18
iptables -L WR_WG2_INPUT -vn --line-numbers 2>/dev/null || :
'@
    'vpn-runtime' = 'echo UTC_EPOCH; date +%s; echo WG1; /usr/bin/awg show wg1 latest-handshakes 2>/dev/null | busybox cut -f2; echo WG2; echo WG2_ENABLE; nvram get wg2_enable; echo WG2_BOOT_FAILURE; grep -aF Boot\ start\ or\ firewall\ setup\ failed /tmp/syslog.log | tail -n 5; if [ -d /sys/class/net/wg2 ]; then echo interface=present; /usr/bin/wg-standard show wg2 listen-port; echo PEER_COUNT; /usr/bin/wg-standard show wg2 latest-handshakes | busybox wc -l; echo HANDSHAKES; /usr/bin/wg-standard show wg2 latest-handshakes | busybox cut -f2; else echo interface=absent; fi'
    'reboot-capability' = 'busybox zcat /proc/config.gz | grep MAGIC_SYSRQ; ls -l /proc/sysrq-trigger /sbin/reboot; if [ -w /proc/sysrq-trigger ]; then echo sysrq_trigger=writable; fi'
    'diagnostic-inventory' = @'
printf 'KERNEL\n'; uname -r
printf 'FIRMWARE\n'; for key in firmver buildno extendno; do printf '%s=' "$key"; printf '%s\n' "$(nvram get "$key")"; done
printf 'TOOLS\n'
for tool in busybox dmesg logread syslogd klogd ifconfig ip iw iwconfig iwpriv ethtool brctl ss netstat ping traceroute tcpdump iperf3 nslookup dig curl wget wg iptables ip6tables ipset conntrack lsmod modinfo lspci hexdump od sha256sum; do
    found=no
    for dir in /bin /sbin /usr/bin /usr/sbin; do
        if [ -x "$dir/$tool" ]; then found="$dir/$tool"; break; fi
    done
    printf '%s=%s\n' "$tool" "$found"
done
printf 'BUSYBOX_SELECTED_APPLETS\n'
busybox --list | grep -E '^(dmesg|logread|hexdump|od|netstat|ip|nslookup|sha256sum|traceroute)$'
printf 'DATA\n'
for node in /tmp/syslog.log /proc/net/dev /proc/interrupts /proc/meminfo /proc/config.gz /proc/net/nf_conntrack /sys/kernel/debug /sys/class/thermal; do
    if [ -r "$node" ]; then printf '%s=readable\n' "$node"; else printf '%s=unavailable\n' "$node"; fi
done
printf 'KERNEL_LOG\n'; if dmesg >/dev/null 2>&1; then echo dmesg=readable; else echo dmesg=unavailable; fi
printf 'DIAGNOSTIC_MOUNTS\n'; grep -E ' (debugfs|tracefs) ' /proc/mounts
printf 'KERNEL_PRINTK\n'; cat /proc/sys/kernel/printk
printf 'KERNEL_CONFIG\n'
busybox zcat /proc/config.gz | grep -E '^(CONFIG_|# CONFIG_)(IKCONFIG(_PROC)?|DEBUG_FS|DYNAMIC_DEBUG|FTRACE|FUNCTION_TRACER|TRACING|KPROBES|KALLSYMS|KALLSYMS_ALL|PROC_FS|PACKET|NETFILTER_XT_TARGET_TRACE|NF_CONNTRACK_PROCFS|THERMAL)(=| is not set)'
'@
    identity          = 'uname -a'
    uptime            = 'uptime'
    mtd               = 'cat /proc/mtd'
    'firmware-readback-1672' = 'echo READBACK_TARGET_BYTES=14595820; mtd_write -l 14595820 dump firmware | sha256sum; echo EXPECTED_1672_SHA256=b2578bc9ea8c1941f1fd0ad8586187a94fc93f475d34099d722e4a9606076eee'
    pci               = 'cat /proc/bus/pci/devices'
    'pci-dump-tools'   = 'command -v busybox 2>/dev/null; busybox --list 2>/dev/null | grep -E "^(od|hexdump|base64|xxd|dd|strings)$"'
    'busybox-version' = 'busybox 2>&1 | head -n 2; command -v busybox 2>/dev/null; ls -l /bin/busybox /usr/bin/busybox 2>&1; busybox --list 2>/dev/null | grep -E "^(od|hexdump|base64|xxd|dd|strings)$"'
    'busybox-image' = 'busybox sha256sum /bin/busybox 2>&1; ls -l /usr/bin/hexdump /usr/bin/od 2>&1; busybox hexdump --help 2>&1 | head -n 25'
    'pci-config'      = @'
for config in /sys/bus/pci/devices/*/config; do
    if [ -r "$config" ]; then
        echo PCI_CONFIG:$config
        busybox hexdump -C -n 4096 "$config"
    else
        echo NO_READABLE_PCI_CONFIG:$config
    fi
done
'@
    'pci-topology'    = @'
for device in /sys/bus/pci/devices/*; do
    echo PCI_DEVICE:$device
    for attribute in vendor device class; do
        if [ -r "$device/$attribute" ]; then
            echo -n "$attribute="
            cat "$device/$attribute"
        fi
    done
    ls -ld "$device" "$device/driver" "$device/subsystem" 2>&1
done
'@
    interfaces        = 'ifconfig -a'
    modules           = 'lsmod'
    'radio-ownership' = @'
for interface in ra0 ra1 ra2 rai0 rai1; do
    ls -ld "/sys/class/net/$interface" "/sys/class/net/$interface/device" "/sys/class/net/$interface/device/driver" "/sys/class/net/$interface/device/driver/module" 2>&1
done
for module in mt76x3_ap mt76x2_ap; do
    ls -ld "/sys/module/$module" "/sys/module/$module/holders" 2>&1
    ls -l "/sys/module/$module/holders/" 2>&1
    grep -H . "/sys/module/$module/refcnt" 2>&1
done
'@
    'wifi-commands'   = 'iwpriv rai0'
    'wifi-associations' = 'for radio in ra0 rai0; do echo RADIO=$radio; iwpriv $radio get_mac_table || exit 1; done'
    'wifi-stats'      = 'iwpriv rai0 stat'
    'wifi2-stats'     = 'iwpriv ra0 stat'
    'band-steering-state' = @'
echo BAND_STEERING_FLAGS
for key in wr_bs_enable wr_bs_apply_state wr_bs_off_confirmed; do
    value=$(nvram get "$key")
    printf '%s=%s\n' "$key" "${value:-unset}"
done
echo BAND_STEERING_PROCESS
ps | grep -Ei '[b]ndstrg|[b]and-?steering' || :
echo BAND_STEERING_LOG
grep -aEi 'band[ -]steering|bndstrg' /tmp/syslog.log | tail -n 25
'@
    'wifi2-start-log' = "grep -aEi 'Band Steering|MT7603|ra2|ra0|RTMP.*(fail|error)|MCU.*(fail|timeout)' /tmp/syslog.log | tail -n 100"
    'wifi2-state'     = 'for key in rt_radio_x mlme_radio_rt rt_guest_enable wr_bs_enable wr_bs_apply_state wr_bs_off_confirmed; do echo $key=$(nvram get $key); done'
    'wifi2-build-fingerprint' = 'busybox sha256sum /sbin/rc /usr/sbin/httpd; for file in /lib/modules/4.4.198/kernel/drivers/net/wireless/mediatek/mt76x3_ap/mt76x3_ap.ko /www/classic-iot-config.js /www/modern/modern-iot.js; do if [ -r "$file" ]; then busybox sha256sum "$file"; fi; done'
    'wifi2-bridges'   = 'for port in /sys/class/net/*/brif/ra0 /sys/class/net/*/brif/ra1 /sys/class/net/*/brif/ra2; do if [ -e "$port" ]; then printf "%s\n" "$port"; fi; done; /usr/sbin/brctl show'
    'wifi-show'       = 'iwpriv rai0 show'
    'iot-baseline' = @'
echo IOT_INTERFACE_COUNTERS
cat /proc/net/dev
for interface in ra0 ra1 ra2; do
    echo IOT_INTERFACE:$interface
    for attribute in ifindex operstate carrier; do
        if [ -r "/sys/class/net/$interface/$attribute" ]; then
            value=$(cat "/sys/class/net/$interface/$attribute" 2>/dev/null)
            if [ $? -eq 0 ]; then
                printf '%s=%s\n' "$attribute" "$value"
            else
                printf '%s=unavailable\n' "$attribute"
            fi
        fi
    done
done
echo IOT_PSM_LOG_TAIL
dmesg | grep -E 'wr_ps event=|mt76x3: ra2 software-off queues-gated' | tail -n 120
'@
    'iot-activation-log' = @'
grep -aE 'IoT boot:|IoT OFF services:|IoT (activation|configuration|OFF) [0-9a-f]{32}:|IoT edit backend registration refused:|IoT initial admission:|IoT initial idle:|IoT driver CLOSE (submit|progress|release):|MT7603 checked CLOSE|IoT network check: IPv4 (interface inventory|route snapshot) unavailable|IoT network check: subnet overlaps an active IPv4 range|IoT network check: (dnsmasq listeners unavailable|(DNS|DHCP) readiness probe failed)' /tmp/syslog.log | tail -n 40
'@
    'iot-client-evidence' = @'
if [ -r /tmp/dnsmasq.leases ]; then
    awk '$3 ~ /^192[.]168[.]40[.]/ {n++} END {print "iot_dhcp_leases=" n+0}' /tmp/dnsmasq.leases
else
    echo iot_dhcp_leases=unavailable
fi
if neighbors=$(ip -4 neigh show dev br-iot 2>/dev/null); then
    printf '%s\n' "$neighbors" | awk '$NF=="REACHABLE" {n++} END {print "iot_reachable_neighbors=" n+0}'
else
    echo iot_reachable_neighbors=unavailable
fi
'@
    'iot-runtime-state' = @'
echo IOT_MAILBOX_RESULT
if [ -r /var/run/wr-iot-control/result ]; then
    busybox head -n 5 /var/run/wr-iot-control/result || echo result=read_failed
elif [ -e /var/run/wr-iot-control/result ]; then
    echo result=unreadable
else
    echo result=absent
fi
echo IOT_CONFIG_RECORD
record=$(nvram get wr_iot_config_v1 2>/dev/null)
if [ $? -ne 0 ]; then
    echo configured_record=query_failed
else
    case "$record" in
        '') echo configured_record=empty ;;
        WR-IOT-CONFIG-1:?*) echo configured_record=recognized_prefix ;;
        *) echo configured_record=unexpected_format ;;
    esac
fi
unset record
echo IOT_NVRAM_RUNTIME_FLAGS
for key in wr_iot_enable wr_iot_ssid wr_iot_profile_t wr_iot_network_t wr_iot_firewall_t; do
    value=$(nvram get "$key" 2>/dev/null)
    if [ $? -eq 0 ]; then printf '%s=%s\n' "$key" "${value:-unset}"; else printf '%s=unavailable\n' "$key"; fi
done
echo IOT_INTERFACE_STATE
for interface in ra0 ra1 ra2; do
    if [ -e "/sys/class/net/$interface" ]; then
        printf '%s=present\n' "$interface"
        for attribute in operstate carrier; do
            if [ -r "/sys/class/net/$interface/$attribute" ]; then
                value=$(cat "/sys/class/net/$interface/$attribute" 2>/dev/null)
                if [ $? -eq 0 ]; then printf '%s_%s=%s\n' "$interface" "$attribute" "$value"; fi
            fi
        done
        ip -o -4 addr show dev "$interface" 2>/dev/null
    else
        printf '%s=absent\n' "$interface"
    fi
done
echo IOT_BRIDGE_MEMBERS
/usr/sbin/brctl show 2>/dev/null
'@
    'log-noise' = @'
# Message shapes only: digits, MAC/IP addresses, DHCP client names and key
# fingerprints are masked before counting. No settings or secrets are read.
norm() {
    sed -e 's/^[A-Z][a-z][a-z] [ 0-9][0-9] [0-9:]* //' \
        -e 's/\[[0-9][0-9]*\]:/:/' \
        -e 's/SHA256:[^ ]*/SHA256:X/g' \
        -e 's/\(DHCP[A-Z]*([^)]*)\).*/\1 .../' \
        -e 's/[0-9a-fA-F][0-9a-fA-F]\([:-][0-9a-fA-F][0-9a-fA-F]\)\{5\}/MAC/g' \
        -e 's/[0-9][0-9]*\(\.[0-9][0-9]*\)\{3\}\(#[0-9]*\)\{0,1\}/IP/g' \
        -e 's/0x[0-9a-fA-F]*/H/g' \
        -e 's/\b[0-9a-f]*[0-9][0-9a-f]*\b/N/g' \
        -e 's/[0-9][0-9]*/N/g' | cut -c1-150
}
echo SYSLOG_SPAN
head -n 1 /tmp/syslog.log | cut -c1-15; tail -n 1 /tmp/syslog.log | cut -c1-15; wc -l < /tmp/syslog.log
echo SYSLOG_TOP
norm < /tmp/syslog.log | sort | uniq -c | sort -rn | head -n 70
echo DMESG_TOP
dmesg | sed 's/^\[ *[0-9.]*\] //' | norm | sort | uniq -c | sort -rn | head -n 40
echo KERNEL_DETAIL
{ grep -a -F 'illegal channel' /tmp/syslog.log; dmesg | grep -a -F 'illegal channel'; } | sed -e 's/[0-9a-fA-F][0-9a-fA-F]\([:-][0-9a-fA-F][0-9a-fA-F]\)\{5\}/MAC/g' | tail -n 3
{ grep -a -F 'assert ' /tmp/syslog.log; dmesg | grep -a -F 'assert '; } | sed -e 's/[0-9a-fA-F][0-9a-fA-F]\([:-][0-9a-fA-F][0-9a-fA-F]\)\{5\}/MAC/g' | tail -n 3
{ grep -a -F 'hqos_handler:drop' /tmp/syslog.log; dmesg | grep -a -F 'hqos_handler:drop'; } | sed -e 's/[0-9a-fA-F][0-9a-fA-F]\([:-][0-9a-fA-F][0-9a-fA-F]\)\{5\}/MAC/g' | tail -n 3
{ grep -a -F 'flush one' /tmp/syslog.log; dmesg | grep -a -F 'flush one'; } | sed -e 's/[0-9a-fA-F][0-9a-fA-F]\([:-][0-9a-fA-F][0-9a-fA-F]\)\{5\}/MAC/g' | tail -n 3
'@
    'syslog-tail' = @'
# Last lines of syslog. Lines that could carry a network name or key are
# dropped whole; MAC addresses are masked.
tail -n 160 /tmp/syslog.log | grep -a -v -i -E 'ssid|psk|passphrase|password|wpa_key|key=|keystr' | sed -e 's/[0-9a-fA-F][0-9a-fA-F]\([:-][0-9a-fA-F][0-9a-fA-F]\)\{5\}/MAC/g' | cut -c1-600
echo KEY_LENGTH_LINES
# Only the driver's length complaints: a slot number and a length, no value.
tail -n 400 /tmp/syslog.log | grep -a -o -E '[A-Za-z0-9_ ]*Str is Invalid key length[^A-Za-z]*' | sort | uniq -c
echo DROPPED_LINES
# Text only up to the keyword: any value after it is not printed.
tail -n 160 /tmp/syslog.log | grep -a -o -i -E '^.{0,90}(ssid|psk|passphrase|password|wpa_key|key=|keystr)' | sed -e 's/[0-9a-fA-F][0-9a-fA-F]\([:-][0-9a-fA-F][0-9a-fA-F]\)\{5\}/MAC/g'
'@
    'rc-pid1-state' = @'
echo RC_PID1_STATUS
grep -E '^(Name|State|SigQ|SigPnd|ShdPnd|SigBlk|SigIgn|SigCgt):' /proc/1/status
printf 'wchan='
cat /proc/1/wchan 2>/dev/null || :
printf '\n'
echo RC_PID1_STACK
cat /proc/1/stack 2>&1 || :
echo RC_CHILDREN
for p in /proc/[0-9]*; do
    ppid=$(awk '/^PPid:/ {print $2}' "$p/status" 2>/dev/null)
    [ "$ppid" = 1 ] || continue
    printf '%s state=%s wchan=%s cmd=' "${p#/proc/}" "$(awk '/^State:/ {print $2}' "$p/status" 2>/dev/null)" "$(cat "$p/wchan" 2>/dev/null)"
    tr '\0' ' ' < "$p/cmdline" 2>/dev/null | cut -c1-120
done
echo RC_NOTIFY_MARKERS
for d in /tmp/rc_notification /tmp/rc_action_incomplete; do
    echo "== $d"
    ls -la $d 2>&1 || :
done
echo RC_SHUTDOWN_LOG
grep -aE 'MT7603 RC shutdown|IoT OFF services|IoT Wi-Fi|fatal signal|shutdown|reboot' /tmp/syslog.log | tail -n 40 || :
'@
    'iot-filter-snapshot' = @'
echo IOT_FILTER_TIME
date; cut -d' ' -f1 /proc/uptime
echo IOT_FILTER_IPV4
/bin/iptables-save -t filter 2>&1 | grep -E '^(\*|COMMIT|-A (INPUT|FORWARD) )' | head -n 120
echo IOT_FILTER_IPV6
/bin/ip6tables-save -t filter 2>&1 | grep -E '^(\*|COMMIT|-A (INPUT|FORWARD) )' | head -n 120
echo IOT_BRIDGE_STATE
cat /proc/sys/net/ipv6/conf/all/disable_ipv6 /proc/sys/net/ipv6/conf/br-iot/disable_ipv6 2>&1 | sed 's/^/disable_ipv6 /'
printf 'br-iot ifalias=%s\n' "$(cat /sys/class/net/br-iot/ifalias 2>&1)"
printf 'ra2 master=%s\n' "$(readlink /sys/class/net/ra2/master 2>&1)"
ls /sys/class/net/br-iot/brif 2>&1 | sed 's/^/br-iot member /'
ip -o link show br-iot 2>&1; ip -o link show ra2 2>&1
echo IOT_ADDRESSES
ip -o -4 addr show 2>&1 | awk '{print $2, $4}'
echo IOT_ROUTES
ip -4 route show table main 2>&1
echo IOT_WAN_NAME
printf 'wan0_ifname_t=%s\n' "$(nvram get wan0_ifname_t 2>/dev/null)"
for key in wr_iot_gateway_t wr_iot_mask_t wr_iot_start_t wr_iot_end_t wr_iot_profile_t wr_iot_network_t wr_iot_firewall_t; do printf '%s=%s\n' "$key" "$(nvram get $key 2>/dev/null)"; done
'@
    'iot-config-diagnostics' = @'
echo IOT_DIAG_TIME
date; cat /proc/sys/kernel/random/boot_id; cut -d' ' -f1 /proc/uptime
echo IOT_MAILBOX_RESULT_STATE_ONLY
if [ -r /var/run/wr-iot-control/result ]; then
    busybox sed -n '3p' /var/run/wr-iot-control/result | sed 's/^/state=/'
else
    echo result=absent
fi
echo IOT_NVRAM_BUDGET_NO_VALUES
printf 'nvram_showall_bytes=%s nvram_showall_lines=%s\n' $(nvram showall 2>/dev/null | wc -c) $(nvram showall 2>/dev/null | wc -l)
nvram show 2>&1 >/dev/null | grep -i -E 'size|left' | head -n 3
value=$(nvram get wr_iot_config_v1 2>/dev/null); printf 'wr_iot_config_v1_length=%s\n' ${#value}; unset value
echo IOT_SYSLOG_ALL_IOT_LINES
grep -a -E 'IoT |wr_iot|wr-iot|MT7603 checked|Band Steering|wr_band' /tmp/syslog.log | grep -v -i -E 'psk|password|passphrase|wpa_key|key=' | tail -n 150
echo IOT_KERNEL_LINES
dmesg | grep -E 'wr_iot|wr-iot|MT7603 checked|IoT |mt76x3: ra2' | grep -v -i -E 'psk|password|passphrase|key=' | tail -n 80
'@
    'temperature-paths' = "find /sys/class/thermal /sys/class/hwmon -type f -name '*temp*' 2>/dev/null"
    'txbf-log'        = "dmesg | grep -iE 'txbf|beamform|implicit|explicit|calibrat|eeprom|efuse'"
}

# Preserve POSIX newlines for fixed multiline checks on Windows checkouts.
$remoteCommand = $remoteCommands[$Check].Replace("`r`n", "`n")
$sshTarget = if ($ViaWg2 -or $Check -eq 'wg2-ssh') { '192.168.31.1' } else { '192.168.20.1' }
$sshArgs = @(
    '-T',
    '-p', '22',
    '-l', 'ASUS',
    '-i', $identityFile,
    '-o', 'BatchMode=yes',
    '-o', 'IdentitiesOnly=yes',
    '-o', 'StrictHostKeyChecking=yes',
    '-o', 'HostKeyAlias=192.168.20.1',
    '-o', 'ConnectTimeout=8',
    '-o', 'ServerAliveInterval=5',
    '-o', 'ServerAliveCountMax=1',
    '-o', 'ClearAllForwardings=yes',
    '-o', 'PermitLocalCommand=no',
    $sshTarget,
    $remoteCommand
)

Write-Host "Read-only router check: $Check (ASUS@${sshTarget}:22; host identity pinned to 192.168.20.1)"
Write-Host 'Allowed command is fixed in this script; no arbitrary remote command input is accepted.'
& $resolvedSsh.Source @sshArgs
exit $LASTEXITCODE
