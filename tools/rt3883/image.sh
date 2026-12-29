#!/usr/bin/env bash
# image.sh SDK CROSS OUTPUT   check the finished kernel and ROMFS of the ASUS RT-N56U A1
set -euo pipefail
sdk=$(realpath "${1:?SDK}") cross=${2:?cross prefix} output=$(realpath "${3:?output directory}")
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
romfs="$sdk/trunk/romfs" kernel="$sdk/trunk/linux-4.4.x" www="$sdk/trunk/romfs/www"
# One build shows every failed check.
failed=0
fail() { echo "RT-N56U A1 image: $*" >&2; failed=1; }
has() { grep -aFq -- "$2" "$romfs/$1" || fail "$1 lacks $2"; }

# Kernel: radio, switch, PCIe and Ethernet of the board.
"${cross}nm" "$kernel/vmlinux" > "$output/vmlinux-symbols.txt"
for symbol in mi_mini_radio_attach mi_mini_factory_read BndStrg_IsClientStay rt3883_pci_probe rt3883_fe_reset \
  rtl8367_init smi_write mi_mini_rbus_dma_idle; do
  grep -Eq " [TtDdBb] $symbol$" "$output/vmlinux-symbols.txt" || fail "vmlinux lacks $symbol"
done
rm "$output/vmlinux-symbols.txt"
for object in drivers/gpio/gpio-{ralink,button-hotplug}.o drivers/leds/leds-gpio.o \
  drivers/watchdog/rt2880_wdt.o drivers/mtd/maps/physmap_of.o drivers/usb/class/usblp.o drivers/usb/host/{ehci,ohci}-platform.o; do
  test -s "$kernel/$object" || fail "the board driver $object was not compiled"
done
module=$(find "$romfs/lib/modules" -name rt3090_ap.ko)
test -s "$module" || fail 'the 2.4 GHz driver is missing'
"${cross}objcopy" -O binary -j .modinfo "$module" "$output/modinfo.bin"
tr '\0' '\n' < "$output/modinfo.bin" | grep -q '^alias=pci:v00001814d00003091' || fail 'the 2.4 GHz driver does not name the RT3092'
rm "$output/modinfo.bin"
for name in sch_htb ip_set ip_set_hash_net ip6table_nat imq ifb amneziawg qmi_wwan option cdc_ether; do
  test -n "$(find "$romfs/lib/modules" -name "$name.ko" -print -quit)" || fail "the router module $name is missing"
done
grep -qx CONFIG_WIREGUARD=y "$kernel/.config" || fail 'the kernel has no WireGuard'
dtb="$kernel/arch/mips/boot/dts/ralink/rt3883-rt-n56u.dtb"
test "$(fdtget -t x "$dtb" /flash@1c000000/partition@50000 reg)" = '50000 790000' || fail 'wrong firmware partition'

# The compiler protects the stack, so the C library must export the guard.
"${cross}readelf" --wide --dyn-syms "$romfs/lib/libc.so.0" "$romfs/lib/ld-uClibc.so.0" > "$output/ssp.txt"
for symbol in __stack_chk_guard __stack_chk_fail; do
  awk -v symbol="$symbol" '$7 != "UND" && ($8 == symbol || index($8, symbol "@") == 1) { found = 1 } END { exit !found }' \
    "$output/ssp.txt" || fail "the C library does not export $symbol"
done
rm "$output/ssp.txt"

# Settings that this board adds or does not have.
test -s "$romfs/usr/sbin/p910nd" || fail 'RAW printing is missing'
test -L "$romfs/sbin/rtl8367" || fail 'the switch command is missing'
has sbin/rc rt3090_ap
has sbin/rc /dev/rtl8367
has usr/sbin/httpd /dev/rtl8367
# The settings that httpd accepts, as its own compiler command reads them.
command=$(grep -E 'gcc .* -c .*variables\.c$' "$output/build.log" | sed 's/ -c / -E -P /; s/ -o [^ ]*//')
[ "$(wc -l <<< "$command")" -eq 1 ] && [ -n "$command" ] || fail 'the compiler command of variables.c is not in the build log'
(cd "$sdk/trunk/user/httpd" && PATH="$(dirname "$cross"):$PATH" bash -c "$command") > "$output/settings.c"
grep -Fq '{"privoxy_enable"' "$output/settings.c" || fail 'the settings of httpd could not be read'
for setting in {rt,wl}_{KickStaRssiLow,AssocReqRssiThres} hw_nat_mode {rt,wl}_HT_80211{KV,R} ddns_ssl ddns2_ssl \
  https_lport https_wopen lprd_enable u2ec_enable usbip_enable iperf3_enable vlmcsd_enable zerotier_enable ss_enable \
  sqm_enable stubby_enable doh_enable; do
  ! grep -Eq "\{ *\"$setting\"" "$output/settings.c" || fail "httpd still accepts $setting"
done
for page in Advanced_WAdvanced2g_Content.asp Advanced_WAdvanced_Content.asp; do
  ! grep -Eq '80211(kv|KV|r\b|R\b)' "$www/$page" || fail "$page offers 802.11k/v/r"
done
! grep -Eq 'KickStaRssiLow"|AssocReqRssiThres"' "$www"/Advanced_Wireless{2g,}_Content.asp || fail 'a page offers signal thresholds'
! grep -Fq 'HW IGMP/MLD snooping' "$www/Advanced_IPTV_Content.asp" || fail 'the IPTV page offers hardware IGMP snooping'

test -x "$romfs/usr/sbin/nfqws2" || fail 'the Zapret2 binary is missing'
test -s "$www/Advanced_Services_Zapret2.asp" || fail 'the Zapret2 page is missing'
grep -Eq '\{ *"zapret2_enable"' "$output/settings.c" || fail 'httpd lacks the Zapret2 setting'

if grep -qx CONFIG_FIRMWARE_INCLUDE_CURL=y "$sdk/trunk/.config"; then
  grep -Eq '\{ *"wr_classic_ipset_enable"' "$output/settings.c" || fail 'httpd lacks the managed IPSet setting'
  for path in usr/bin/curl usr/sbin/wr-classic-ipset-watch usr/sbin/wr-classic-ipset-apply usr/sbin/wr-classic-ipset-refresh; do
    test -x "$romfs/$path" || fail "managed IPSet lacks $path"
  done
  test -s "$www/Advanced_Services_IPSet.asp" || fail 'the managed IPSet page is missing'
else
  ! grep -Eq '\{ *"wr_classic_ipset_enable"' "$output/settings.c" || fail 'httpd offers managed IPSet without curl'
  test ! -e "$www/Advanced_Services_IPSet.asp" || fail 'the managed IPSet page is present without curl'
fi

rm "$output/settings.c"

# Services left out of the compact A1 profile: no program, no page and no menu entry.
for path in usr/bin/openssl usr/sbin/stubby usr/sbin/https_dns_proxy \
  usr/bin/ss-local usr/bin/ss-redir usr/bin/zerotier-one usr/bin/zerotier-cli \
  sbin/ntfs-3g sbin/mke2fs sbin/dosfsck usr/sbin/tcpdump usr/bin/socat usr/bin/iperf3 usr/bin/vlmcsd usr/sbin/vlmcsd \
  sbin/usbip sbin/usbipd usr/sbin/lpd usr/sbin/u2ec \
  www/Shadowsocks.asp www/Advanced_zerotier.asp www/Advanced_SQM.asp www/Advanced_Services_DoT.asp \
  www/Advanced_Services_DoH.asp; do
  test ! -e "$romfs/$path" || fail "the excluded file $path is in the image"
done
python3 - "$www" <<'PY'
import re
import sys
from pathlib import Path

www = Path(sys.argv[1])
broken = set()
for page in [*www.glob("*.asp"), *www.glob("device-map/*.asp")]:
    text = page.read_text(encoding="utf-8", errors="replace")
    for link in re.findall(r"""href=["']/?([\w./-]+\.asp)""", text):
        if not ((www / link).is_file() or (page.parent / link).is_file()):
            broken.add(f"{page.name}: {link}")
print("\n".join(["Links to pages outside the image:", *sorted(broken)]) if broken else "PASS every page link has its page")
PY
python3 -B "$repo/.internal/firmware/overlay/padavan-4.4/candidates/mi-mini/verify-band-steering-image.py" "$sdk" --nm "${cross}nm" \
  --board "ASUS RT-N56U A1" --builtin rt3883/rt2860v2 --module rt3883/rt3090 --module-file rt3090_ap.ko \
  --output "$output/band-steering-image.json"
[ "$failed" = 0 ] || exit 1
echo 'PASS RT-N56U A1 hardware, Band Steering and excluded services in the image'
