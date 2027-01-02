#!/usr/bin/env bash
# image.sh install PRODUCT SDK CROSS          add the board programs to ROMFS before romfs.post
# image.sh verify  PRODUCT SDK CROSS OUTPUT   check the finished kernel and ROMFS
set -euo pipefail
action=${1:?action} board=${2:?product} sdk=$(realpath "$3") cross=${4:?cross prefix}
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
port="$repo/.internal/firmware/overlay/padavan-4.4/candidates/mi-mini"
trunk="$sdk/trunk" romfs="$sdk/trunk/romfs" kernel="$sdk/trunk/linux-4.4.x"
programs="apcli-status uplink printer-scan switch-plan"
radio_5g=$(python3 "$repo/tools/recipient/registry.py" --get "$board" radio_5g)
# The uplink program chooses between two bands.
if [ "$radio_5g" = none ]; then programs="apcli-status printer-scan switch-plan"; fi

if [ "$action" = install ]; then
  sockets=$(python3 "$repo/tools/recipient/registry.py" --get "$board" ports | tr -d '[] ')
  bash "$port/build-mimini-swconfig.sh" "$kernel" "${cross}gcc" "$romfs"
  install -d "$romfs/usr/bin"
  install -m 0755 "$port/mimini-switch-stage" "$port/mimini-boot-status" "$romfs/usr/bin/"
  for name in $programs; do
    # clock_gettime is in librt on this uClibc.
    "${cross}gcc" -std=gnu99 -Wall -Wextra -Werror -Os "-DSOCKET_PORTS=$sockets" \
      "$port/mimini-$name.c" -o "$romfs/usr/bin/mimini-$name" -lrt
    "${cross}strip" "$romfs/usr/bin/mimini-$name"
  done
  exit 0
fi

output=${5:?output directory}
fail() { echo "MT7620 image: $*" >&2; exit 1; }
"${cross}nm" "$kernel/vmlinux" > "$output/vmlinux-symbols.txt"
for symbol in mt7620_esw_init mi_mini_factory_read mi_mini_radio_attach mi_mini_probe; do
  grep -Eq " [tT] $symbol$" "$output/vmlinux-symbols.txt" || fail "vmlinux lacks $symbol"
done
for symbol in mi_mini_rbus_dma_idle mi_mini_rbus_rings_retained; do
  grep -Eq " [bBdD] $symbol$" "$output/vmlinux-symbols.txt" || fail "vmlinux lacks the RBUS stop state $symbol"
done
rm "$output/vmlinux-symbols.txt"
for object in drivers/gpio/gpio-{ralink,button-hotplug}.o drivers/leds/leds-gpio.o drivers/regulator/fixed.o \
  drivers/watchdog/rt2880_wdt.o drivers/usb/class/usblp.o drivers/usb/host/{ehci,ohci}-platform.o; do
  test -s "$kernel/$object" || fail "the board driver $object was not compiled"
done
for name in sch_htb ip_set ip_set_hash_net ip6table_nat imq ifb; do
  test -n "$(find "$romfs/lib/modules" -name "$name.ko" -print -quit)" || fail "the router module $name is missing"
done
for name in $programs switch-stage boot-status; do
  test -x "$romfs/usr/bin/mimini-$name" || fail "mimini-$name is missing"
done
test -x "$romfs/usr/sbin/swconfig"
test -s "$romfs/lib/libnl-tiny.so"
for file in usr/sbin/p910nd usr/sbin/lpd; do test -s "$romfs/$file" || fail "$file is missing"; done
rm -rf "$output/plan" && mkdir "$output/plan"
sockets=$(python3 "$repo/tools/recipient/registry.py" --get "$board" ports)
for mode in $(seq 0 "$(tr -cd , <<< "$sockets" | wc -c)") repeater; do
  timeout 15s qemu-mipsel-static -L "$romfs" "$romfs/usr/bin/mimini-switch-plan" "$mode" > "$output/plan/$mode.txt"
done
python3 - "$output/plan" "$sockets" <<'PY'
import json, sys
from pathlib import Path
folder, sockets = Path(sys.argv[1]), json.loads(sys.argv[2])
for mode in range(len(sockets)):
    wan = (folder / f"{mode}.txt").read_text().splitlines()[1]
    if wan != f"vlan 2: {sockets[mode]} 6t":
        raise SystemExit(f"socket {mode} is not the WAN port of this board: {wan}")
PY
rm -r "$output/plan"
# The settings that this hardware adds or does not have.
www="$romfs/www"
for setting in mimini_repeater mimini_uplink_band; do
  grep -Fq "name=\"$setting\"" "$www/Advanced_WAN_Content.asp" || fail "the WAN page lacks $setting"
  grep -aFq "$setting" "$romfs/usr/sbin/httpd" || fail "httpd lacks $setting"
done
markers=(/usr/bin/mimini-switch-stage)
if [ "$radio_5g" != none ]; then markers+=('/usr/bin/mimini-uplink run' mimini_uplink_active auto5 auto2); fi
for marker in "${markers[@]}"; do
  grep -aFq "$marker" "$romfs/sbin/rc" || fail "rc lacks $marker"
done
for setting in vlan_vid_cpu wan_stb_iso ether_jumbo; do
  ! grep -aFwq "$setting" "$romfs/usr/sbin/httpd" || fail "httpd still accepts $setting"
done
! grep -Fq 'HW IGMP/MLD snooping' "$www/Advanced_IPTV_Content.asp" || fail 'the IPTV page offers hardware IGMP snooping'
grep -Fq 'id="mi-mini-printer-windows-help"' "$www/Advanced_Printer_others.asp" || fail 'the printer help is missing'
for language in EN RU UK; do
  keys=(Uplink Uplink_Band Uplink_Help)
  if [ "$radio_5g" != none ]; then keys+=(Uplink_Auto5 Uplink_Auto2); fi
  for key in "${keys[@]}" Printer_Title Printer_Windows Printer_Sharing; do
    grep -q "^MiMini_$key=." "$www/$language.dict" || fail "$language.dict lacks MiMini_$key"
  done
done
python3 -B "$port/hide-unsupported-2g-roaming.py" "$sdk" --verify-image
python3 -B "$port/add-network-printer-inventory.py" "$sdk" --verify-image
if [ "$radio_5g" = none ]; then
  # One radio: no PCIe, no radio module, no Band Steering and nothing that offers a second band.
  ! grep -Eq '^CONFIG_(PCI|MT76X2_AP|MT76X3_AP|RT_BAND_STEERING)=' "$kernel/.config" || fail 'the kernel has a second radio or Band Steering'
  test -z "$(find "$romfs/lib/modules" -path '*wireless/mediatek*' -name 'mt76*.ko' -print -quit)" || fail 'the image has a radio module'
  for file in usr/sbin/wr-band-steering usr/bin/mimini-uplink sbin/radio5_toggle; do
    test ! -e "$romfs/$file" || fail "$file needs a second radio"
  done
  if grep -rlaE 'wr_bs_enable|wr-band-status' "$www" "$romfs/usr/sbin/httpd" "$romfs/sbin/rc"; then fail 'Band Steering is still offered'; fi
  ! grep -Eq 'mimini_uplink_band", "(5|auto5|auto2)"' "$www/Advanced_WAN_Content.asp" || fail 'the WAN page offers a 5 GHz uplink'
  command=$(grep -E 'gcc .* -c .*web_ex\.c$' "$output/build.log" | sed 's/ -c / -E -P /; s/ -o [^ ]*//')
  test "$(wc -l <<< "$command")" -eq 1 && test -n "$command" || fail 'the compiler command of web_ex.c is not in the build log'
  capabilities=$(cd "$sdk/trunk/user/httpd" && PATH="$(dirname "$cross"):$PATH" bash -c "$command" | tr -s '[:space:]' ' ')
  grep -Fq ' has_inic_mii, 1, 0, has_5g_vht,' <<< "$capabilities" || fail 'httpd reports other radios'
  ! grep -Eq 'has_[25]g_band_steering = 1' <<< "$capabilities" || fail 'httpd reports Band Steering'
  echo "PASS $board hardware, one radio, repeater and printing in the image"
  exit 0
fi
python3 -B "$port/verify-band-steering-image.py" "$sdk" --nm "${cross}nm" --output "$output/band-steering-image.json"
echo "PASS $board hardware, repeater and printing in the image"
