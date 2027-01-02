#!/usr/bin/env bash
# image.sh install PRODUCT SDK CROSS          add the board programs to ROMFS before romfs.post
# image.sh verify  PRODUCT SDK CROSS OUTPUT   check the finished kernel and ROMFS
set -euo pipefail
action=${1:?action} board=${2:?product} sdk=$(realpath "$3") cross=${4:?cross prefix}
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
port="$repo/.internal/firmware/overlay/padavan-4.4/candidates/mi-mini"
romfs="$sdk/trunk/romfs" kernel="$sdk/trunk/linux-4.4.x" www="$sdk/trunk/romfs/www"

if [ "$action" = install ]; then
  sockets=$(python3 "$repo/tools/recipient/registry.py" --get "$board" ports | tr -d '[] ')
  bash "$port/build-mimini-swconfig.sh" "$kernel" "${cross}gcc" "$romfs"
  install -d "$romfs/usr/bin"
  # The same VLAN plan as on MT7620; only swconfig knows the switch by another name.
  grep -qx 'switch=mt7620' "$port/mimini-switch-stage"
  sed 's/^switch=mt7620$/switch=rt305x/' "$port/mimini-switch-stage" > "$romfs/usr/bin/mimini-switch-stage"
  chmod 0755 "$romfs/usr/bin/mimini-switch-stage"
  "${cross}gcc" -std=gnu99 -Wall -Wextra -Werror -Os "-DSOCKET_PORTS=$sockets" \
    "$port/mimini-switch-plan.c" -o "$romfs/usr/bin/mimini-switch-plan"
  "${cross}strip" "$romfs/usr/bin/mimini-switch-plan"
  exit 0
fi

output=${5:?output directory}
get() { python3 "$repo/tools/recipient/registry.py" --get "$board" "$1"; }
radio_5g=$(get radio_5g) image_format=$(get image_format) excluded=$(get excluded)
has() { [[ "$excluded" != *"'$1'"* ]]; }
# One build shows every failed check.
failed=0
fail() { echo "MT7628 image: $*" >&2; failed=1; }

# Band Steering is in both radio drivers or in none.
steering_symbols() {
  if has WR_BAND_STEERING; then
    for symbol in BndStrg_{Init,CheckConnectionReq,MsgHandle}; do
      grep -Eq " [tT] $symbol$" "$output/radio-symbols.txt" || fail "the $1 driver lacks $symbol"
    done
  else
    ! grep -Eiq 'bndstrg|band_?steering' "$output/radio-symbols.txt" || fail "the $1 driver contains Band Steering"
  fi
}

# Kernel: Ethernet, switch and the radio modules of the board.
"${cross}nm" "$kernel/vmlinux" > "$output/vmlinux-symbols.txt"
for symbol in mt7628_esw_start rt305x_esw_set_bc_status mt_mtd_read_nm_wifi fe_probe; do
  grep -Eq " [tT] $symbol$" "$output/vmlinux-symbols.txt" || fail "vmlinux lacks $symbol"
done
if [ "$radio_5g" != none ]; then
  grep -Eq ' [tT] mt7620_pci_probe$' "$output/vmlinux-symbols.txt" || fail 'vmlinux lacks the PCIe driver'
fi
if [ "$image_format" = tplink-v3 ]; then
  grep -Eq ' [tT] mtdsplit_parse_tplink$' "$output/vmlinux-symbols.txt" ||
    fail 'the kernel cannot find the root file system behind a TP-Link header'
fi
rm "$output/vmlinux-symbols.txt"
for object in drivers/gpio/gpio-{mt7621,button-hotplug}.o drivers/leds/leds-gpio.o drivers/watchdog/mt7621_wdt.o \
  drivers/spi/spi-mt7621.o drivers/net/ethernet/mediatek/{esw_rt3050,soc_rt3050}.o; do
  test -s "$kernel/$object" || fail "the board driver $object was not compiled"
done
module=$(find "$romfs/lib/modules" -name mt7628_ap.ko)
test -s "$module" || fail 'the 2.4 GHz driver is missing'
"${cross}nm" "$module" > "$output/radio-symbols.txt"
for symbol in RRM_CfgInit FT_CfgInitial ApCliIfUp Set_GreenAP_Proc Set_AP_KickStaRssiLow_Proc; do
  grep -Eq " [tT] $symbol$" "$output/radio-symbols.txt" || fail "the 2.4 GHz driver lacks $symbol"
done
! grep -Eq ' U mt_mtd_write_nm_wifi$' "$output/radio-symbols.txt" || fail 'the 2.4 GHz driver can write the Factory partition'
grep -Eq ' U mt_mtd_read_nm_wifi$' "$output/radio-symbols.txt" || fail 'the 2.4 GHz driver does not read the Factory partition'
steering_symbols '2.4 GHz'
if [ "$radio_5g" = MT7610E ]; then
  module=$(find "$romfs/lib/modules" -name mt7610_ap.ko)
  test -s "$module" || fail 'the 5 GHz driver is missing'
  "${cross}nm" "$module" > "$output/radio-symbols.txt"
  steering_symbols '5 GHz'
fi
rm "$output/radio-symbols.txt"
modules=(ip_set ip_set_hash_net ip6table_nat)
if has QOS; then modules+=(sch_htb); fi
if has IMQ; then modules+=(imq); fi
if has IFB; then modules+=(ifb); fi
for name in "${modules[@]}"; do
  test -n "$(find "$romfs/lib/modules" -name "$name.ko" -print -quit)" || fail "the router module $name is missing"
done
dtb="$kernel/arch/mips/boot/dts/ralink/$(get dts).dtb"
python3 - "$repo" "$board" "$dtb" <<'PY' || failed=1
import os
import subprocess
import sys

sys.path.insert(0, sys.argv[1] + "/tools/recipient")
from registry import board

target, dtb = board(sys.argv[2]), sys.argv[3]
flash = "/palmbus@10000000/spi@b00/flash@0"


def get(*arguments):
    return subprocess.run(["fdtget", *arguments], check=True, capture_output=True, text=True).stdout.split()


end, writable, partitions, problems = 0, {}, {}, []
for node in sorted((name for name in get("-l", dtb, flash) if name.startswith("partition@")),
                   key=lambda name: int(name.split("@")[1], 16)):
    start, size = (int(value, 16) for value in get("-t", "x", dtb, f"{flash}/{node}", "reg"))
    label = " ".join(get(dtb, f"{flash}/{node}", "label"))
    if start != end:
        problems.append(f"{label} starts at {start:#x}, not at {end:#x}")
    end = start + size
    partitions[label] = (start, size)
    if "read-only" not in get("-p", dtb, f"{flash}/{node}"):
        writable[label] = (start, size)
if end != target["flash_capacity_bytes"]:
    problems.append(f"the partitions end at {end:#x}")
if set(writable) != {"firmware", "Config", "Storage"}:
    problems.append("writable partitions: " + ", ".join(sorted(writable)))
elif writable["firmware"][1] != target["limit"]:
    problems.append("the firmware partition differs from the registry")
if target["image_format"] == "tplink-v3" and writable.get("firmware", (0,))[0] != int(target["tplink"]["flash_offset"], 16):
    problems.append("the firmware partition does not start where the bootloader looks for it")
if os.environ.get("R4CM_BREED_CANDIDATE") == "true":
    expected = {"Bootloader": (0, 0x30000), "Config": (0x30000, 0x10000),
                "Factory": (0x40000, 0x10000), "firmware": (0x50000, 0xf70000),
                "Storage": (0xfc0000, 0x40000)}
    if partitions != expected:
        problems.append("the Breed partitions differ from the historical R4CM map")
if problems:
    raise SystemExit("MT7628 image: flash layout: " + "; ".join(problems))
print("PASS the device tree covers the flash; only firmware, Config and Storage are writable")
PY

# Sockets: the plan of every WAN position, printed by the program of the image.
for file in usr/bin/mimini-switch-stage usr/bin/mimini-switch-plan usr/sbin/swconfig; do
  test -x "$romfs/$file" || fail "$file is missing"
done
grep -qx 'switch=rt305x' "$romfs/usr/bin/mimini-switch-stage" || fail 'the switch script names another switch'
test -s "$romfs/lib/libnl-tiny.so" || fail 'libnl-tiny is missing'
grep -aFq /usr/bin/mimini-switch-stage "$romfs/sbin/rc" || fail 'rc does not set the switch'
rm -rf "$output/plan" && mkdir "$output/plan"
for mode in $(seq 0 $(($(get ports | tr -cd , | wc -c)))) repeater; do
  timeout 15s qemu-mipsel-static -L "$romfs" "$romfs/usr/bin/mimini-switch-plan" "$mode" > "$output/plan/$mode.txt"
done
python3 - "$output/plan" "$(get ports)" <<'PY' || failed=1
import json
import sys
from pathlib import Path

folder, sockets = Path(sys.argv[1]), json.loads(sys.argv[2])
for mode in range(len(sockets)):
    wan = (folder / f"{mode}.txt").read_text().splitlines()[1]
    if wan != f"vlan 2: {sockets[mode]} 6t":
        raise SystemExit(f"socket {mode} is not the WAN port of this board: {wan}")
PY
rm -r "$output/plan"

# Nothing of the hardware that this board does not have.
for name in 'mt76x2*' 'mt76x3*' 'mt7603*' 'mt7612*' 'mt7615*' 'usbcore*' 'xhci*' 'ehci*' 'usb-storage*' 'usbip*'; do
  found=$(find "$romfs/lib/modules" -name "$name.ko" -print -quit)
  test -z "$found" || fail "the image has a module for absent hardware: ${found##*/}"
done
absent=(sbin/usbip usr/sbin/p910nd usr/sbin/u2ec usr/sbin/lpd)
if [ "$radio_5g" = none ]; then absent+=(sbin/radio5_toggle); fi
# Services that the board leaves out, most of them because of its flash.
if ! has WR_BAND_STEERING; then absent+=(usr/sbin/wr-band-steering usr/sbin/wr-band-steering-ctl); fi
if ! has WIREGUARD; then absent+=(usr/bin/wg usr/bin/wgc.sh usr/bin/wgs.sh www/vpnsrv.asp www/vpncli.asp www/vpn_clients.asp www/amneziawg.json); fi
if ! has AMNEZIAWG; then absent+=(usr/bin/awg); fi
if ! has SSREDIR; then absent+=(usr/bin/ss-redir usr/bin/ss-local); fi
if ! has ZEROTIER; then absent+=(usr/bin/zerotier-one); fi
if ! has PRIVOXY; then absent+=(usr/sbin/privoxy); fi
if ! has STUBBY; then absent+=(usr/sbin/stubby); fi
if ! has HTTPS; then absent+=(usr/bin/https-cert.sh); fi
if ! has OPENSSL_EXE; then absent+=(usr/bin/openssl); fi
for path in "${absent[@]}"; do
  test ! -e "$romfs/$path" && test ! -L "$romfs/$path" || fail "$path is in the image"
done
if has ZAPRET2; then
  bash "$repo/tools/zapret2/check-image.sh" "$romfs" "$kernel/.config" || failed=1
fi
# The address lists of IPSet, also those for Zapret2, come over HTTPS.
if has CURL; then
  curl=$(timeout 15s qemu-mipsel-static -L "$romfs" "$romfs/usr/bin/curl" --version) || true
  grep -Eq '^Protocols:.* https( |$)' <<< "$curl" || fail 'curl does not support HTTPS'
  tar tzf "$romfs/etc_ro/certs.tgz" | grep -x certs/ca-certificates.crt > /dev/null || fail 'curl has no root certificates'
  if has QUIC; then
    grep -Eq '^Features:.*[[:space:]]HTTP3([[:space:]]|$)' <<< "$curl" || fail 'curl has no HTTP/3 support'
  elif grep -q HTTP3 <<< "$curl"; then
    fail 'curl was built with QUIC'
  fi
fi
options='USB|MT76X2_AP|MT76X3_AP' radios=1,\ 1
if has WR_BAND_STEERING; then
  # The shared checks of the image cover the files, rc and the page of the service.
  protocols=$(timeout 15s qemu-mipsel-static -L "$romfs" "$romfs/usr/sbin/wr-band-steering" --help) || true
  for line in '2.4 GHz driver protocol: WR_MT76X2' '5 GHz driver protocol: WR_MT7610'; do
    grep -Fxq "$line" <<< "$protocols" || fail "the Band Steering service was not built for \"$line\""
  done
  grep -Fxq CONFIG_RT_BAND_STEERING=y "$kernel/.config" || fail 'the kernel has no Band Steering'
else
  if grep -rlaE 'wr_bs_enable|wr-band-status' "$www" "$romfs/usr/sbin/httpd" "$romfs/sbin/rc"; then
    fail 'Band Steering is still offered'
  fi
  options="RT_BAND_STEERING|$options"
fi
if [ "$radio_5g" = none ]; then options="PCI|$options" radios=1,\ 0; fi
if grep -Eq "^CONFIG_($options)=" "$kernel/.config"; then
  fail 'the kernel has USB, a bus, a radio or Band Steering that the board does not have'
fi
# The capabilities that httpd reports hide the pages of absent hardware.
command=$(grep -E 'gcc .* -c .*web_ex\.c$' "$output/build.log" | sed 's/ -c / -E -P /; s/ -o [^ ]*//')
if [ "$(wc -l <<< "$command")" -eq 1 ] && [ -n "$command" ]; then
  capabilities=$(cd "$sdk/trunk/user/httpd" && PATH="$(dirname "$cross"):$PATH" bash -c "$command" | tr -s '[:space:]' ' ')
  # The arguments of support_2g_radio() and support_5g_radio(), of support_num_usb(), and of support_num_ephy().
  grep -Fq " has_inic_mii, $radios, has_5g_vht," <<< "$capabilities" || fail 'httpd reports other radios'
  sockets=$(get ports | tr -cd , | wc -c)
  grep -Fq " has_usb3, 0, has_stor, has_switch_type, $((sockets + 1))," <<< "$capabilities" || fail 'httpd reports USB or other sockets'
  # The page of 2.4 GHz has the control for both bands.
  if has WR_BAND_STEERING; then
    grep -Fq 'has_2g_band_steering = 1; has_5g_band_steering = 0;' <<< "$capabilities" || fail 'httpd does not report Band Steering'
  else
    ! grep -Eq 'has_[25]g_band_steering = 1' <<< "$capabilities" || fail 'httpd reports Band Steering'
  fi
else
  fail 'the compiler command of web_ex.c is not in the build log'
fi
for setting in vlan_vid_cpu wan_stb_iso ether_jumbo ether_eee controlrate_broadcast; do
  ! grep -aFwq "$setting" "$romfs/usr/sbin/httpd" || fail "httpd still accepts $setting"
done
! grep -Fq 'name="ether_eee"' "$www/Advanced_Switch_Content.asp" || fail 'the switch page offers EEE'
! grep -Fq 'HW IGMP/MLD snooping' "$www/Advanced_IPTV_Content.asp" || fail 'the IPTV page offers hardware IGMP snooping'
grep -Fq '802.11k (Radio Resource Management)' "$www/Advanced_WAdvanced2g_Content.asp" || fail 'the 802.11k setting is missing'
if [ "$radio_5g" = none ]; then
  grep -Fq '<tr style="display:none"><th><#WR_WIFI_SHARED_Label#>' "$www/Advanced_Wireless2g_Content.asp" ||
    fail 'the Wi-Fi page offers to share settings with a second band'
fi
if [ "$image_format" = tplink-v3 ]; then
  grep -aFq 'Romfile' "$romfs/sbin/rc" || fail 'rc does not read the MAC address of the router'
  grep -aFq 'MacAddress=' "$romfs/sbin/rc" || fail 'the Wi-Fi drivers do not get their MAC addresses'
  grep -aFq 'TP-Link image' "$romfs/usr/sbin/httpd" || fail 'the update page does not check a TP-Link image'
fi
[ "$failed" = 0 ] || exit 1
if has WR_BAND_STEERING; then steering='Band Steering in both drivers'; else steering='no Band Steering'; fi
echo "PASS $board: only the MT7628 hardware of the board in the image; $steering, no USB"
