#!/bin/sh
# Compile-probe configuration only. Not a MI-MINI boot/firmware configuration.
set -eu
kernel=$1
cross=$2
make -C "$kernel" ARCH=mips CROSS_COMPILE="$cross" rt305x_defconfig
probe_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
probe_dtb=mt7620a-mi-mini-dual-radio-probe
dt_dir="$kernel/arch/mips/boot/dts/ralink"
install -m 0644 "$probe_dir/mt7620a-mi-mini-wmac-probe.dts" "$probe_dir/mt7620a-mi-mini-storage-probe.dts" "$probe_dir/mt7620a-mi-mini-ethernet-probe.dts" "$probe_dir/mt7620a-mi-mini-radio-probe.dts" "$probe_dir/$probe_dtb.dts" "$dt_dir/"
cd "$kernel"
bash scripts/config --set-str RALINK_BUILTIN_DTB_NAME "$probe_dtb"
bash scripts/config --enable MTD_SPLIT_FIRMWARE --enable MTD_SPLIT_UIMAGE_FW --enable SPI_RT2880
bash scripts/config --disable SOC_RT305X --disable SOC_RT288X \
    --disable SOC_RT3883 --disable SOC_MT7621 --enable SOC_MT7620 \
    --enable OF --enable NET --enable IPV6 --enable WIRELESS --enable WLAN --enable USB --enable USB_PRINTER \
    --enable USB_EHCI_HCD --enable USB_EHCI_HCD_PLATFORM --enable USB_OHCI_HCD --enable USB_OHCI_HCD_PLATFORM --enable PHY_RALINK_USB \
    --enable NETFILTER --enable NETFILTER_NETLINK --module IP6_NF_IPTABLES --module IP6_NF_FILTER \
    --disable RAETH --enable SWCONFIG --enable VLAN_8021Q --enable BRIDGE --enable NET_VENDOR_MEDIATEK --enable NET_MEDIATEK_MT7620 \
    --enable WL_MEDIATEK --enable WIFI_DRIVER --enable MI_MINI_RADIO \
    --set-val MI_MINI_RADIO_RAM_MB 128 --disable RT_MEMORY_OPTIMIZATION \
    --disable CC_OPTIMIZE_FOR_SIZE \
    --enable MTD --enable MTD_PARTITIONS --enable PCI --enable GPIO_SYSFS \
    --enable RT2860V2_AP_LLTD --enable RT2860V2_AP_WDS \
    --enable RT2860V2_AP_MBSS --enable RT2860V2_AP_MBSS_NEW_MBSSID_MODE \
    --enable RT_SECOND_IF_MT7612E --enable MODULES --module MT76X2_AP --enable MT76X2_AP_APCLI \
    --enable RT2860V2_AP_APCLI --enable RT2860V2_AP_GREENAP \
    --disable RT_ATE --disable RT_VIDEO_TURBINE --disable RA_HW_NAT_WIFI
if [ "${3:-false}" = true ]; then
    bash scripts/config --enable RT_DOT11K_RRM --enable RT_DOT11R_FT
fi
if [ "${4:-false}" = true ]; then
    bash scripts/config --module USBIP_CORE --module USBIP_HOST \
        --disable USBIP_VHCI_HCD --disable USBIP_DEBUG
fi
if [ "${5:-false}" = true ]; then
    bash scripts/config --enable RT_BAND_STEERING
fi
# The WR1200JS VPN stack: WireGuard built in, AmneziaWG as a module.
# add-amneziawg.py must have installed net/amneziawg before this runs.
if [ "${7:-false}" = true ]; then
    test -s net/amneziawg/Kconfig
    bash scripts/config --enable WIREGUARD --module AMNEZIAWG
fi
make ARCH=mips CROSS_COMPILE="$cross" olddefconfig
if [ "${7:-false}" = true ]; then
    grep -qx CONFIG_WIREGUARD=y .config
    grep -qx CONFIG_AMNEZIAWG=m .config
fi
if [ "${5:-false}" = true ]; then
    grep -qx CONFIG_RT_BAND_STEERING=y .config
fi
grep -qx 'CONFIG_IP6_NF_IPTABLES=m' .config
grep -qx 'CONFIG_IP6_NF_FILTER=m' .config
grep -qx CONFIG_BUILTIN_DTB=y .config || { echo "Mi Mini DTB embedding is not enabled" >&2; exit 1; }
grep -Fxq "CONFIG_RALINK_BUILTIN_DTB_NAME=\"$probe_dtb\"" .config || { echo "Mi Mini probe DTB name is missing" >&2; exit 1; }
grep -qx CONFIG_MTD_SPLIT_UIMAGE_FW=y .config
grep -qx CONFIG_SPI_RT2880=y .config
grep -Fxq "CONFIG_RALINK_BUILTIN_DTB_NAME=\"$probe_dtb\"" .config || { echo "Mi Mini probe DTB name is missing" >&2; exit 1; }
if [ "${4:-false}" = true ]; then
    grep -qx CONFIG_USBIP_CORE=m .config
    grep -qx CONFIG_USBIP_HOST=m .config
    grep -qx '# CONFIG_USBIP_VHCI_HCD is not set' .config
fi
if [ "${3:-false}" = true ]; then
    grep -qx CONFIG_RT_DOT11K_RRM=y .config
    grep -qx CONFIG_RT_DOT11R_FT=y .config
fi
for key in SOC_MT7620 PCI GPIO_SYSFS USB USB_PRINTER USB_EHCI_HCD_PLATFORM USB_OHCI_HCD_PLATFORM PHY_RALINK_USB NETFILTER NETFILTER_NETLINK SWCONFIG VLAN_8021Q BRIDGE NET_MEDIATEK_MT7620 NET_MEDIATEK_GSW_MT7620 MI_MINI_RADIO RT2860V2_AP RT2860V2_AP_WDS \
           RT2860V2_AP_MBSS RT2860V2_AP_APCLI \
           RT_SECOND_IF_MT7612E MODULES IPV6 MT76X2_AP_APCLI; do
    grep -qx "CONFIG_${key}=y" .config || {
        echo "Required compile-probe selection did not survive Kconfig: $key" >&2
        exit 1
    }
done
grep -qx 'CONFIG_MT76X2_AP=m' .config || {
    echo 'MT7612E must remain a separate module' >&2
    exit 1
}
grep -qx 'CONFIG_MI_MINI_RADIO_RAM_MB=128' .config || {
    echo 'Radio ring-sizing RAM setting did not survive Kconfig' >&2
    exit 1
}
if grep -qx 'CONFIG_SOC_MT7621=y' .config; then
    echo 'Probe configuration retained the wrong SoC' >&2
    exit 1
fi
make ARCH=mips CROSS_COMPILE="$cross" prepare
make ARCH=mips CROSS_COMPILE="$cross" -j2 dtbs
dtb="arch/mips/boot/dts/ralink/$probe_dtb.dtb"
test -s "$dtb"
scripts/dtc/dtc -I dtb -O dts "$dtb" > mi-mini-probe.decoded.dts
grep -q "ralink,rt2880-spi" mi-mini-probe.decoded.dts
grep -q "mtk,mtkmips-pinmux" mi-mini-probe.decoded.dts
grep -q "resets = <.* 0x12>;" mi-mini-probe.decoded.dts
python3 - mi-mini-probe.decoded.dts <<'PYTHON'
import re
import sys
from pathlib import Path

source = Path(sys.argv[1]).read_text()
if 'mediatek,portmap = "r1cm";' not in source:
    raise SystemExit("Missing R1CM switch port mapping in DTB")
expected = {"spi@b00": "okay", "ethernet@10100000": "okay",
            "gsw@10110000": "okay", "wmac@10180000": "okay",
            "pcie@10140000": "okay", "usb@101c0000": "okay",
            "usb@101c1000": "okay"}
for node, status in expected.items():
    pattern = re.escape(node) + r'\s*\{[^}]*?status = "' + status + '"'
    if not re.search(pattern, source, re.S):
        raise SystemExit(f"Unexpected Mi Mini DTB status for {node}: expected {status}")
PYTHON
make ARCH=mips CROSS_COMPILE="$cross" V=1 -j2 \
    drivers/net/wireless/mediatek/mi-mini/ drivers/net/wireless/mediatek/mt76x2_ap/ \
    drivers/net/wireless/wifi_utility/mt_wifi_mtd.o
if [ "${3:-false}" = true ]; then
    for object in common/rrm.o common/ft.o ap/ap_ftkd.o; do
        test -s "drivers/net/wireless/mediatek/mt76x2/$object" || {
            echo "Missing MT7612E 802.11k/r probe object: $object" >&2
            exit 1
        }
    done
fi
if [ "${5:-false}" = true ]; then
    for driver in mi-mini mt76x2; do
        test -s "drivers/net/wireless/mediatek/$driver/ap/ap_band_steering.o" || {
            echo "Missing Band Steering object for $driver" >&2
            exit 1
        }
    done
fi
if [ "${6:-false}" = true ]; then
    test -s drivers/net/wireless/mediatek/mt76x2/common/wnm.o || {
        echo 'Missing MT7612E BSS transition probe object' >&2
        exit 1
    }
fi
echo 'Radio and MTD objects compiled; starting isolated full vmlinux link.'
make ARCH=mips CROSS_COMPILE="$cross" -j2 vmlinux
make ARCH=mips CROSS_COMPILE="$cross" -j2 modules
test -s drivers/net/wireless/mediatek/mt76x2_ap/mt76x2_ap.ko
test -s drivers/usb/class/usblp.o
if [ "${4:-false}" = true ]; then
    test -s drivers/usb/usbip/usbip-core.ko
    test -s drivers/usb/usbip/usbip-host.ko
fi
if [ "${7:-false}" = true ]; then
    test -s net/amneziawg/amneziawg.ko
    test -s net/wireguard/built-in.o
fi
test -s drivers/net/wireless/mediatek/mt76x2/ap/ap_apcli.o
"${cross}nm" vmlinux > mi-mini-vmlinux-symbols.txt
if [ "${5:-false}" = true ]; then
    "${cross}nm" drivers/net/wireless/mediatek/mt76x2_ap/mt76x2_ap.ko > mi-mini-mt7612e-symbols.txt
    for symbols in mi-mini-vmlinux-symbols.txt mi-mini-mt7612e-symbols.txt; do
        grep -Eq ' [tT] BndStrg_MsgHandle$' "$symbols" || {
            echo "Band Steering handler is missing from $symbols" >&2
            exit 1
        }
    done
fi
for symbol in mi_mini_factory_read mi_mini_factory_write mi_mini_radio_attach mi_mini_probe; do
    grep -Eq " [tT] ${symbol}$" mi-mini-vmlinux-symbols.txt || {
        echo "Candidate symbol missing from linked kernel: $symbol" >&2
        exit 1
    }
done
dtb_start=$(awk '$3 == "__dtb_start" {print "0x" $1}' mi-mini-vmlinux-symbols.txt)
dtb_end=$(awk '$3 == "__dtb_end" {print "0x" $1}' mi-mini-vmlinux-symbols.txt)
test -n "$dtb_start" && test -n "$dtb_end"
dtb_bytes=$((dtb_end - dtb_start))
test "$dtb_bytes" -gt 40
echo "Embedded Mi Mini DTB bytes: $dtb_bytes"
echo 'Isolated vmlinux linked with the candidate; no board boot or firmware-image validation.'
