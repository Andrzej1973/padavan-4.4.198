#!/usr/bin/env bash
# Compile the Xiaomi Mi Router 4C kernel and DTB probe on a scratch SDK.
set -euo pipefail

sdk=$(realpath -- "${1:?Path to a prepared Linux 4.4.302 SDK is required}")
compiler=$(realpath -- "${2:?Path to mipsel-linux-uclibc-gcc is required}")
output=$(realpath -m -- "${3:?New build directory is required}")
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
kernel="$sdk/trunk/linux-4.4.x"
dts="$kernel/arch/mips/boot/dts/ralink"
board=${4:-mi-4c}
case "$board" in
    mi-4c) ;;
    tl-wr840n-v4)
        if [[ "${MI4C_RADIO_COMPILE_PROBE:-false}" == true ||
              "${MI4C_BACKPORT_COMPILE_PROBE:-false}" == true ]]; then
            echo "The WR840N v4 probe requires the radio to remain disabled" >&2
            exit 1
        fi
        ;;
    *) echo "Unsupported MT7628 probe board: $board" >&2; exit 1 ;;
esac
dtb_name="mt7628an-$board-probe"
test "$(make -s -C "$kernel" kernelversion)" = 4.4.302
test -x "$compiler"
test "$(basename "$compiler")" = mipsel-linux-uclibc-gcc
mkdir -- "$output"
python3 "$repo/tools/mt7628/stage-volatile-nvram.py" "$kernel"
# The Mi Mini source bundle contains both switch families. For MT7628, select
# its RT3050/RT5350 frame engine instead of Mi Mini's GSW/MT7530 path.
ethernet=$(python3 -B "$repo/.internal/firmware/overlay/padavan-4.4/candidates/mi-mini/stage-mimini-lede-ethernet.py" \
    "$output/ethernet-source")
# Defer Ethernet probing until the board's MAC partition is available.
python3 - "$ethernet/mtk_eth_soc.c" "$board" <<'PYMAC'
import sys
from pathlib import Path

path = Path(sys.argv[1])
board = sys.argv[2]
source = path.read_text()
probe = 'bool r1cm = of_machine_is_compatible("padavan,mt7620a");'
mac = 'of_machine_is_compatible("padavan,mt7620a") ? NULL :'
compat = {"mi-4c": "xiaomi,mi-router-4c", "tl-wr840n-v4": "tplink,tl-wr840n-v4"}[board]
candidate = f'of_machine_is_compatible("{compat}")'
if source.count(probe) != 1 or source.count(mac) != 1:
    raise SystemExit("Unexpected board MAC driver integration")
source = source.replace(probe, probe[:-1] + " ||\n\t\t    " + candidate + ";", 1)
source = source.replace(mac, '(of_machine_is_compatible("padavan,mt7620a") ||\n'
                        '\t\t    ' + candidate + ') ? NULL :', 1)
if board == "tl-wr840n-v4":
    # The retail SPI dump stores the primary MAC at Romfile + 0xf100.
    for old, new in (('get_mtd_device_nm("Factory")', 'get_mtd_device_nm("Romfile")'),
                     ('mtd_read(factory, 0x28,', 'mtd_read(factory, 0xf100,'),
                     ('invalid or unreadable Factory MAC:', 'invalid or unreadable Romfile MAC:')):
        if source.count(old) != 1:
            raise SystemExit(f"Unexpected WR840N MAC source anchor: {old}")
        source = source.replace(old, new, 1)
path.write_text(source)
PYMAC
cp -a -- "$ethernet/." "$kernel/drivers/net/ethernet/mediatek/"
cp "$repo/tools/mt7628/dts/$dtb_name.dts" "$dts/"
if [[ "$board" == tl-wr840n-v4 ]]; then
    cp "$repo/tools/mt7628/dts/mt7628an-padavan.dtsi" "$dts/"
fi
if [[ "${MI4C_RADIO_COMPILE_PROBE:-false}" == true &&
      "${MI4C_BACKPORT_COMPILE_PROBE:-false}" == true ]]; then
    board_dts="$dts/mt7628an-mi-4c-probe.dts"
    grep -Fq 'status = "disabled";' "$board_dts"
    sed -i '/^[[:space:]]*wmac@10300000 {/,/^[[:space:]]*};/s/status = "disabled";/status = "okay";/' "$board_dts"
fi
cp "$repo/.internal/firmware/overlay/padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config" "$output/.config"

# The SDK Kconfig selects BUILTIN_DTB only for MT7621.
ralink_config="$kernel/arch/mips/ralink/Kconfig"
grep -Eq '^[[:space:]]*config SOC_MT7620$' "$ralink_config"
sed -i '/^[[:space:]]*config SOC_MT7620$/a\		select BUILTIN_DTB' "$ralink_config"

# The SDK utility unconditionally builds its PCI compatibility shim.
# Keep the flash helpers available for integrated radio bring-up.
utility="$kernel/drivers/net/wireless/wifi_utility/Makefile"
grep -Fxq 'wifi_utility-objs := mt_wifi_mtd.o pci_mediatek_rbus.o' "$utility"
sed -i 's/^wifi_utility-objs := mt_wifi_mtd.o pci_mediatek_rbus.o$/wifi_utility-y := mt_wifi_mtd.o\nwifi_utility-$(CONFIG_PCI) += pci_mediatek_rbus.o/' "$utility"

"$kernel/scripts/config" --file "$output/.config" \
    -e SOC_MT7620 -d SOC_MT7621 -d RALINK_MT7621 -d SMP -d PCI \
    --set-str RALINK_BUILTIN_DTB_NAME "$dtb_name" \
    -e INPUT -e INPUT_KEYBOARD -e KEYBOARD_GPIO_POLLED \
    -e SPI -e SPI_MT7621 -d SPI_RT2880 -e MTD -e MTD_SPI_NOR -e MTD_M25P80 \
    -d USB -d RAETH -e PHYLIB -e SWCONFIG -e VLAN_8021Q -e BRIDGE -e BRIDGE_IGMP_SNOOPING -e NET_VENDOR_MEDIATEK \
    -e NET_MEDIATEK_RT3050 -d NET_MEDIATEK_MT7620 -d NET_MEDIATEK_MT7621 \
    -e NF_CONNTRACK_EVENTS -d MT7603E_RLT_AP_SUPPORT -d RT_SECOND_IF_MT7612E
if [[ "$board" == tl-wr840n-v4 ]]; then
    "$kernel/scripts/config" --file "$output/.config" \
        -d WLAN -d CFG80211 -d MAC80211 -d WIFI_DRIVER -d MT7603E_RLT_WIFI
fi
if [[ "${MI4C_RADIO_COMPILE_PROBE:-false}" == true && "${MI4C_BACKPORT_COMPILE_PROBE:-false}" != true ]]; then
    "$kernel/scripts/config" --file "$output/.config" -e CFG80211 -e MAC80211
fi
if [[ "${MI4C_BACKPORT_COMPILE_PROBE:-false}" == true ]]; then
    "$kernel/scripts/config" --file "$output/.config" -d CFG80211 -d MAC80211 -e CRYPTO_GCM -e CRYPTO_CCM
fi
make_args=(-C "$kernel" O="$output" ARCH=mips "CROSS_COMPILE=${compiler%gcc}")
if command -v ccache >/dev/null; then
    make_args+=("CC=ccache $compiler")
fi
make "${make_args[@]}" olddefconfig
if [[ "$board" == tl-wr840n-v4 ]] &&
   grep -Eq '^CONFIG_(WLAN|CFG80211|MAC80211|WIFI_DRIVER|MT7603E_RLT_WIFI|MT7603E_RLT_AP_SUPPORT|RT_SECOND_IF_MT7612E)=[ym]$' "$output/.config"; then
    echo 'Unexpected Wi-Fi driver support in the WR840N kernel probe' >&2
    exit 1
fi
grep -qx 'CONFIG_BUILTIN_DTB=y' "$output/.config"
grep -qx 'CONFIG_SOC_MT7620=y' "$output/.config"
grep -Fxq "CONFIG_RALINK_BUILTIN_DTB_NAME=\"$dtb_name\"" "$output/.config"
grep -qx 'CONFIG_NET_MEDIATEK_RT3050=y' "$output/.config"
grep -qx 'CONFIG_NET_MEDIATEK_ESW_RT3050=y' "$output/.config"
for option in SPI_MT7621 MTD_SPI_NOR MTD_M25P80 MTD_OF_PARTS NF_CONNTRACK_EVENTS GPIO_MT7621 SWCONFIG VLAN_8021Q BRIDGE BRIDGE_IGMP_SNOOPING; do
    grep -qx "CONFIG_${option}=y" "$output/.config"
done
grep -qx 'CONFIG_KEYBOARD_GPIO_POLLED=y' "$output/.config"
grep -qx 'CONFIG_LEDS_GPIO=y' "$output/.config"
if grep -Eq '^CONFIG_(USB|PCI|RAETH)=[ym]$' "$output/.config"; then
    echo "Unexpected USB, PCI or vendor Ethernet support in the 4C kernel" >&2
    exit 1
fi
make "${make_args[@]}" -j"${MI4C_JOBS:-2}" dtbs drivers/net/ethernet/mediatek/
artifacts=("arch/mips/boot/dts/ralink/$dtb_name.dtb"
           drivers/net/ethernet/mediatek/built-in.o)
if [[ "${MI4C_RADIO_COMPILE_PROBE:-false}" == true ]]; then
    archive=${MI4C_MT76_ARCHIVE:?Pinned mt76 archive required for the radio probe}
    bash "$repo/tools/mt7628/stage-radio-firmware.sh" "$archive" "$output/mt76-firmware"
    mkdir -- "$output/mt76-source"
    tar -xf "$archive" --strip-components=1 -C "$output/mt76-source"
    # Linux 4.4 types ieee80211_channel.band as enum ieee80211_band.
    # Its IEEE80211_BAND_2GHZ value aliases the newer nl80211 constant.
    radio_dir="$output/mt76-source"
    if [[ "${MI4C_BACKPORT_COMPILE_PROBE:-false}" != true ]]; then
    grep -qx 'CONFIG_MAC80211=y' "$output/.config"
    grep -Fq 'c->band == NL80211_BAND_2GHZ' "$radio_dir/mt76.h"
    sed -i -e 's/\bNL80211_BAND_2GHZ\b/IEEE80211_BAND_2GHZ/g' \
        -e 's/\bNL80211_BAND_5GHZ\b/IEEE80211_BAND_5GHZ/g' \
        "$radio_dir/mt76.h" "$radio_dir/mac80211.c" "$radio_dir"/mt7603*.c
    fi
    # The platform driver is sufficient for MT7628. Drop the PCI-only objects.
    grep -Fxq 'obj-m := mt76.o mt76x2e.o mt7603e.o' "$radio_dir/Makefile"
    sed -i -e 's/^obj-m := mt76.o mt76x2e.o mt7603e.o$/obj-m := mt76.o mt7603e.o/' \
        -e 's/mt7603_pci.o mt7603_soc.o/mt7603_soc.o/' "$radio_dir/Makefile"
    # devm_ioremap_resource() reports a failed mapping as an error pointer.
    platform="$radio_dir/mt7603_soc.c"
    grep -Fq 'if (!mem_base)' "$platform"
    sed -i '/if (!mem_base)/,+2 {s/if (!mem_base)/if (IS_ERR(mem_base))/; s/return -EINVAL;/return PTR_ERR(mem_base);/;}' "$platform"
    # Probe failure must detach the IRQ handler before freeing its context.
    python3 - "$platform" <<'PYIRQ'
import sys
from pathlib import Path

path = Path(sys.argv[1])
source = path.read_text()
before = "\tret = mt7603_register_device(dev);\n\tif (ret)\n\t\tgoto error;"
after = ("\tret = mt7603_register_device(dev);\n"
         "\tif (ret) {\n"
         "\t\tdevm_free_irq(dev->mt76.dev, irq, dev);\n"
         "\t\tgoto error;\n"
         "\t}")
if source.count(before) != 1:
    raise SystemExit("Unexpected MT7628 platform registration sequence")
path.write_text(source.replace(before, after, 1))
PYIRQ

    # The 4C requires board-specific Factory calibration and a valid radio MAC.
    python3 - "$radio_dir/mt7603_eeprom.c" <<'PYEEPROM'
import sys
from pathlib import Path

path = Path(sys.argv[1])
source = path.read_text()

def replace_once(before, after):
    global source
    if source.count(before) != 1:
        raise SystemExit("Unexpected MT7603 EEPROM source")
    source = source.replace(before, after, 1)

replace_once('#include "mt7603.h"', '#include <linux/etherdevice.h>\n\n#include "mt7603.h"')
replace_once(
    "\treturn mt7603_efuse_init(dev);",
    "\tif (is_mt7628(dev) && ret == 0) {\n"
    "\t\tdev_err(dev->mt76.dev, \"Factory EEPROM read failed\\n\");\n"
    "\t\treturn -EINVAL;\n"
    "\t}\n\n\treturn mt7603_efuse_init(dev);",
)
replace_once(
    "\tif (mt7603_check_eeprom(&dev->mt76) == 0)\n"
    "\t\tmt7603_apply_cal_free_data(dev, dev->mt76.otp.data);",
    "\tif (is_mt7628(dev)) {\n"
    "\t\tconst u8 *eeprom = dev->mt76.eeprom.data;\n\n"
    "\t\tif (get_unaligned_le16(eeprom) != 0x7628 ||\n"
    "\t\t    !is_valid_ether_addr(eeprom + MT_EE_MAC_ADDR)) {\n"
    "\t\t\tdev_err(dev->mt76.dev, \"Invalid MT7628 Factory EEPROM\\n\");\n"
    "\t\t\treturn -EINVAL;\n"
    "\t\t}\n"
    "\t\tif (dev->mt76.otp.data)\n"
    "\t\t\tmt7603_apply_cal_free_data(dev, dev->mt76.otp.data);\n"
    "\t} else if (mt7603_check_eeprom(&dev->mt76) == 0 && dev->mt76.otp.data) {\n"
    "\t\tmt7603_apply_cal_free_data(dev, dev->mt76.otp.data);\n"
    "\t}",
)
replace_once(
    "\telse\n\t\tmemcpy(dev->mt76.eeprom.data, dev->mt76.otp.data,",
    "\telse if (dev->mt76.otp.data)\n"
    "\t\tmemcpy(dev->mt76.eeprom.data, dev->mt76.otp.data,",
)
path.write_text(source)
PYEEPROM
    if [[ "${MI4C_BACKPORT_COMPILE_PROBE:-false}" != true ]]; then
    compat="$output/mt76-compat/include"
    mkdir -p -- "$compat/linux"
    curl -fsSL --retry 3 https://raw.githubusercontent.com/torvalds/linux/v4.9/include/linux/bitfield.h \
        -o "$compat/linux/bitfield.h"
    printf '%s  %s\n' 08c6293be94546a7959adea0806679066af4416d2507c8826189acb6d3c7d306 \
        "$compat/linux/bitfield.h" | sha256sum --check
    make "${make_args[@]}" -j"${MI4C_JOBS:-2}" modules_prepare
    make "${make_args[@]}" -j"${MI4C_JOBS:-2}" "M=$output/mt76-source" \
        "KCFLAGS=-I$compat" mt7603_soc.o
    artifacts+=(mt76-source/mt7603_soc.o)
    fi
fi
if [ "${MI4C_COMPILE_PROBE_ONLY:-false}" != true ]; then
    make "${make_args[@]}" -j"${MI4C_JOBS:-2}" vmlinux
    nvram="$output/drivers/nvram/nvram_linux.o"
    "${compiler%gcc}nm" "$nvram" > "$output/nvram-symbols.txt"
    grep -Eq '[[:space:]]T[[:space:]]nvram_commit$' "$output/nvram-symbols.txt"
    if grep -Eq '[[:space:]]U[[:space:]]mt_mtd_(read|write)_nm_wifi$' "$output/nvram-symbols.txt"; then
        echo 'Unexpected flash I/O in the Mi Router 4C NVRAM driver' >&2
        exit 1
    fi
    artifacts+=(vmlinux nvram-symbols.txt)
    if [[ "${MI4C_BACKPORT_COMPILE_PROBE:-false}" == true ]]; then
        make "${make_args[@]}" -j"${MI4C_JOBS:-2}" modules
        test -s "$output/Module.symvers"
        curl -fsSL --retry 3 https://downloads.openwrt.org/sources/compat-wireless-2017-01-31.tar.xz \
            -o "$output/compat-wireless.tar.xz"
        backport="$output/wireless-backport"
        bash "$repo/tools/mt7628/stage-mac80211-backport.sh" "$output/compat-wireless.tar.xz" "$backport"
        cat > "$backport/defconfigs/mi4c" <<'CONFIG'
CPTCFG_CFG80211=m
CPTCFG_MAC80211=m
CPTCFG_MAC80211_RC_MINSTREL=y
CPTCFG_MAC80211_RC_MINSTREL_HT=y
CONFIG
        backport_args=(-C "$backport" "KLIB_BUILD=$output" ARCH=mips "CROSS_COMPILE=${compiler%gcc}")
        if command -v ccache >/dev/null; then
            backport_args+=("CC=ccache $compiler")
        fi
        # kconf runs on the build host. Build it before passing target CC.
        make -C "$backport/kconf" CC=cc conf
        make -C "$backport" "KLIB_BUILD=$output" ARCH=mips "CROSS_COMPILE=${compiler%gcc}" defconfig-mi4c
        grep -qx 'CPTCFG_CFG80211=m' "$backport/.config"
        grep -qx 'CPTCFG_MAC80211=m' "$backport/.config"
        grep -qx 'CONFIG_CRYPTO_CCM=y' "$output/.config"
        if grep -Eq '^CPTCFG_BPAUTO_BUILD_CRYPTO_CCM=[ym]$' "$backport/.config"; then
            echo "Backport selected duplicate CCM support" >&2
            exit 1
        fi
        make "${backport_args[@]}" -j"${MI4C_JOBS:-2}" modules
        test -s "$backport/Module.symvers"
        artifacts+=(wireless-backport/.config
                    wireless-backport/Module.symvers
                    wireless-backport/compat/compat.ko
                    wireless-backport/net/wireless/cfg80211.ko
                    wireless-backport/net/mac80211/mac80211.ko)
    fi
    if [[ "${MI4C_RADIO_COMPILE_PROBE:-false}" == true ]]; then
        if [[ "${MI4C_BACKPORT_COMPILE_PROBE:-false}" == true ]]; then
            includes="-I$backport/backport-include/uapi -I$backport/backport-include"
            includes+=" -I$backport/include/uapi -I$backport/include"
            includes+=" -include $backport/backport-include/backport/autoconf.h"
            includes+=" -include $backport/backport-include/backport/backport.h"
            # Use the same metadata definitions as the backport's Kbuild.
            backport_defines=$(make -s -f "$backport/versions" -f - print-defines <<'MAKE'
print-defines:
	@printf '%s\n' '-DCPTCFG_VERSION=\"$(BACKPORTS_VERSION)\" -DCPTCFG_KERNEL_VERSION=\"$(BACKPORTED_KERNEL_VERSION)\" -DCPTCFG_KERNEL_NAME=\"$(BACKPORTED_KERNEL_NAME)\"'
MAKE
)
            make "${make_args[@]}" -j"${MI4C_JOBS:-2}" "M=$radio_dir" \
                "NOSTDINC_FLAGS=$includes $backport_defines" "KCFLAGS=-Wno-error=missing-attributes" \
                "KBUILD_EXTRA_SYMBOLS=$backport/Module.symvers" modules
            artifacts+=(mt76-source/mt7603_soc.o)
        else
            make "${make_args[@]}" -j"${MI4C_JOBS:-2}" modules
            test -s "$output/Module.symvers"
            make "${make_args[@]}" -j"${MI4C_JOBS:-2}" "M=$radio_dir" "KCFLAGS=-I$compat" modules
        fi
        artifacts+=(mt76-source/mt76.ko mt76-source/mt7603e.ko)
    fi
fi
(
    cd -- "$output"
    sha256sum -- "${artifacts[@]}" > SHA256SUMS
)
