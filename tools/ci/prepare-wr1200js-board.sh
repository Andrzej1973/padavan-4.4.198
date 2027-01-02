#!/usr/bin/env bash
# Prepare the pinned WR1200JS source tree, board overlay, packages and kernel configuration.
# Keep GitHub Actions' default Bash failure behavior when invoked as a script.
set -e -o pipefail

source tools/ci-negative-checks.sh
python3 tools/prepare-mt76x2-file-read.py padavan-4.4
python3 tools/prepare-mwan-shell.py padavan-4.4
python3 tools/prepare-build-identity.py padavan-4.4 \
  --number "$FIRMWARE_BUILD_NUMBER" --commit "$SOURCE_SHA"
patch --batch --forward -p1 -d padavan-4.4 \
  < .internal/firmware/overlay/padavan-4.4/patches/zram-service.diff
# Runtime WAN role override: lets rc move the WAN role to another
# external socket while the board's original socket stays isolated.
patch --batch --forward -p1 -d padavan-4.4 \
  < .internal/firmware/overlay/padavan-4.4/patches/wan-port-runtime.diff
python3 tools/wan-port/verify-runtime-patch.py padavan-4.4
# Wire rc to the override: wan_src_phy names the WAN socket, the board
# socket stays isolated, tagged sockets are refused.
python3 .internal/firmware/overlay/padavan-4.4/scripts/integrate-wan-port.py padavan-4.4
python3 tools/wan-port/verify-service-integration.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/scripts/integrate-vpn-profiles.py padavan-4.4
python3 tools/vpn-profiles/prepare-storage-permissions.py padavan-4.4
python3 tools/zapret2/prepare-package.py padavan-4.4 \
  --config .internal/firmware/boards/profiles/wr1200js.config
python3 .internal/firmware/overlay/padavan-4.4/scripts/allow-vpn-management.py padavan-4.4
python3 tools/wan-port/prepare-web.py padavan-4.4
node tools/wan-port/check-web.js padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/scripts/fix-web-event-masks.py padavan-4.4
python3 tools/prepare-zram-status-web.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/scripts/add-json-route.py padavan-4.4
mkdir -p padavan-4.4/trunk/libs/libqrencode
cp .internal/firmware/overlay/padavan-4.4/trunk/libs/libqrencode/Makefile \
  padavan-4.4/trunk/libs/libqrencode/Makefile
python3 .internal/firmware/overlay/padavan-4.4/scripts/add-qrencode.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/scripts/add-udpxy-selector.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/scripts/prepare-ttyd-optional.py padavan-4.4
mkdir -p padavan-4.4/trunk/user/ndisc6
cp .internal/firmware/overlay/padavan-4.4/trunk/user/ndisc6/Makefile \
  padavan-4.4/trunk/user/ndisc6/Makefile
python3 .internal/firmware/overlay/padavan-4.4/scripts/add-ndisc6.py padavan-4.4
mkdir -p padavan-4.4/trunk/libs/libudev padavan-4.4/trunk/user/usbip
cp .internal/firmware/overlay/padavan-4.4/trunk/libs/libudev/Makefile \
  padavan-4.4/trunk/libs/libudev/Makefile
cp .internal/firmware/overlay/padavan-4.4/trunk/user/usbip/Makefile \
  padavan-4.4/trunk/user/usbip/Makefile
cp .internal/firmware/overlay/padavan-4.4/trunk/linux-4.4.x/tools/usb/usbip/src/usbip_network.{c,h} \
  padavan-4.4/trunk/linux-4.4.x/tools/usb/usbip/src/
python3 .internal/firmware/overlay/padavan-4.4/scripts/add-usbip.py padavan-4.4
python3 tools/prepare-usbip-status.py padavan-4.4 --config .internal/firmware/boards/profiles/wr1200js.config
python3 tools/usbip/prepare-firewall.py padavan-4.4 --config .internal/firmware/boards/profiles/wr1200js.config
python3 tools/usbip/prepare-lifecycle.py padavan-4.4 --config .internal/firmware/boards/profiles/wr1200js.config
python3 tools/usbip/prepare-web.py padavan-4.4 --config .internal/firmware/boards/profiles/wr1200js.config
python3 tools/usbip/prepare-inventory.py padavan-4.4 --config .internal/firmware/boards/profiles/wr1200js.config
python3 tools/usbip/prepare-http-actions.py padavan-4.4 --config .internal/firmware/boards/profiles/wr1200js.config
python3 tools/usbip/prepare-action-view.py padavan-4.4 --config .internal/firmware/boards/profiles/wr1200js.config
python3 tools/usbip/prepare-export-settings.py padavan-4.4 --config .internal/firmware/boards/profiles/wr1200js.config
python3 tools/usbip/prepare-settings-view.py padavan-4.4 --config .internal/firmware/boards/profiles/wr1200js.config
cp tools/usbip/service.sh tools/usbip/firewall-policy.sh padavan-4.4/trunk/user/usbip/
cp tools/usbip/device-policy.sh tools/usbip/device-action.sh padavan-4.4/trunk/user/usbip/
cp tools/usbip/restore.sh padavan-4.4/trunk/user/usbip/
cp tools/usbip/export-table.c tools/usbip/export-store.h tools/usbip/export-codec.h tools/usbip/export-rules.h padavan-4.4/trunk/user/usbip/
cp .internal/firmware/overlay/padavan-4.4/trunk/linux-4.4.x/tools/usb/usbip/libsrc/usbip_common.c \
  padavan-4.4/trunk/linux-4.4.x/tools/usb/usbip/libsrc/usbip_common.c
python3 .internal/firmware/overlay/padavan-4.4/scripts/add-amneziawg.py padavan-4.4 amnezia-source
python3 .internal/firmware/overlay/padavan-4.4/scripts/prepare-openssl35.py padavan-4.4 amnezia-source \
  --archive .internal/firmware/dependencies/sources/archives/openssl-3.5.10.tar.gz
python3 .internal/firmware/overlay/padavan-4.4/scripts/prepare-quic.py padavan-4.4 amnezia-source --source-lock .internal/firmware/dependencies/sources.lock.json
python3 .internal/firmware/overlay/padavan-4.4/scripts/add-lua-selector.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/scripts/add-fs-tools-selector.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/scripts/add-tproxy-selector.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/ports/sqm/prepare-lifecycle.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/ports/sqm/prepare-web.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/ports/sqm/prepare-packaging.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/ports/qos/prepare-packaging.py padavan-4.4
sh -n padavan-4.4/trunk/user/sqm-qos/scripts/run.sh
python3 -B tools/check-cake-default.py padavan-4.4
python3 -B tools/check-cake-image.py
python3 .internal/firmware/overlay/padavan-4.4/scripts/add-amneziawg-nvram.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/scripts/add-amneziawg-lifecycle.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/scripts/add-amneziawg-firewall.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/scripts/add-amneziawg-web-capabilities.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/scripts/add-amneziawg-web-actions.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/scripts/add-amneziawg-web-assets.py padavan-4.4
python3 tools/prepare-service-toggle-colors.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/scripts/add-amneziawg-vpn-labels.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/scripts/add-amneziawg-pages.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/scripts/localize-wireguard-page.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/scripts/localize-inherited-dicts.py padavan-4.4
python3 tools/prepare-flash-save-feedback.py padavan-4.4
python3 tools/prepare-classic-power-controls.py padavan-4.4
python3 tools/wifi-capabilities/apply-board-capabilities.py padavan-4.4 \
  --manifest tools/wifi-capabilities/boards/wr1200js.json
# The AmneziaWG step above replaces vpncli.asp wholesale, so the
# stored-profile table must be injected after every page copy.
python3 tools/vpn-profiles/prepare-web.py padavan-4.4
python3 tools/vpn-profiles/check-web.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/scripts/add-wr1200js-footer-credit.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/scripts/localize-rssi-thresholds.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/scripts/preserve-ddns-defaults.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/scripts/add-logo-ddns-selectors.py padavan-4.4 amnezia-source
python3 tools/prepare-inadyn.py padavan-4.4 --source-lock .internal/firmware/dependencies/sources.lock.json
python3 tools/prepare-security-sources.py padavan-4.4
python3 tools/prepare-miniupnpd.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/scripts/integrate-eoip.py padavan-4.4
python3 tools/eoip/prepare-defaults.py padavan-4.4 --config .internal/firmware/boards/profiles/wr1200js.config
python3 .internal/firmware/overlay/padavan-4.4/scripts/integrate-dnsmasq-regex.py padavan-4.4 amnezia-source
python3 .internal/firmware/overlay/padavan-4.4/scripts/integrate-wpad.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/scripts/harden-zerotier-lifecycle.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/ports/zerotier/prepare-ui-lifecycle.py padavan-4.4
python3 .internal/firmware/overlay/padavan-4.4/ports/zerotier/prepare-build.py padavan-4.4 \
  --prepare-script tools/prepare-zerotier-source.py
sh -n padavan-4.4/trunk/user/zerotier/zerotier.sh
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_STUBBY=y$' .internal/firmware/boards/profiles/wr1200js.config; then
  python3 .internal/firmware/overlay/padavan-4.4/ports/stubby/integrate-build.py padavan-4.4 \
    --config .internal/firmware/boards/profiles/wr1200js.config
fi
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_PRIVOXY=y$' .internal/firmware/boards/profiles/wr1200js.config; then
  python3 .internal/firmware/overlay/padavan-4.4/ports/privoxy/integrate-port.py padavan-4.4 \
    --config .internal/firmware/boards/profiles/wr1200js.config
  recipe=padavan-4.4/trunk/libs/libpcre2/Makefile
  grep -Fxq 'SRC_NAME = pcre2-10.49' "$recipe"
  sed -i -e 's/pcre2-10[.]49/pcre2-10.50/g' \
    -e 's/^SRC_SHA256 = .*/SRC_SHA256 = 7fab184d17d8f24f52deb4eb3782af7484541913cbc75295c5d292b1cf9e1a1d/' "$recipe"
  cp .internal/firmware/dependencies/sources/archives/pcre2-10.50.tar.bz2 "$(dirname "$recipe")/"
  make -C "$(dirname "$recipe")" download_test
fi
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_DOH=y$' .internal/firmware/boards/profiles/wr1200js.config; then
  python3 .internal/firmware/overlay/padavan-4.4/ports/doh/integrate-port.py padavan-4.4 \
    --config .internal/firmware/boards/profiles/wr1200js.config --upstream-candidate
fi
python3 tools/prepare-dns-process-status.py padavan-4.4
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_PRIVOXY=y$' .internal/firmware/boards/profiles/wr1200js.config; then
  python3 tools/prepare-privoxy-status.py padavan-4.4
fi
if ci_grep '^CONFIG_FIRMWARE_INCLUDE_IPERF3=y$' .internal/firmware/boards/profiles/wr1200js.config; then
  python3 tools/prepare-iperf3-status.py padavan-4.4
fi
python3 tools/prepare-ssh-status.py padavan-4.4
python3 tools/prepare-cron-status.py padavan-4.4
python3 tools/prepare-discovery-status.py padavan-4.4
python3 tools/prepare-wr1200js-cpu-watchdog.py padavan-4.4
python3 tools/prepare-vpn-interface-status.py padavan-4.4
cp .internal/firmware/overlay/padavan-4.4/trunk/user/rp-l2tp/Makefile \
  padavan-4.4/trunk/user/rp-l2tp/Makefile
cp .internal/firmware/overlay/padavan-4.4/trunk/user/ntfs-3g/Makefile \
  padavan-4.4/trunk/user/ntfs-3g/Makefile
cp .internal/firmware/overlay/padavan-4.4/trunk/configs/boards/WR1200JS/board.h \
  padavan-4.4/trunk/configs/boards/WR1200JS/board.h
cp .internal/firmware/overlay/padavan-4.4/trunk/configs/boards/WR1200JS/partitions.config \
  padavan-4.4/trunk/configs/boards/WR1200JS/partitions.config
# Keep rejected hunks for the vendor-kernel adaptation if a
# third-party IMQ backport does not match this pinned tree.
if ! patch --batch --forward -p1 \
    -d padavan-4.4/trunk/linux-4.4.x \
    < .internal/firmware/overlay/padavan-4.4/patches/linux-4.4-imq.diff; then
  python3 .internal/firmware/overlay/padavan-4.4/scripts/apply-imq-vendor.py
fi
# Merge only USB/PHY and disk filesystem configuration from the one-USB reference board,
# retaining the complete WR1200JS radio and board-specific kernel config.
python3 - <<'PY'
from pathlib import Path
import re
source = Path("padavan-4.4/trunk/configs/boards/K2P-USB/kernel-4.4.x.config").read_text()
target_path = Path("padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config")
target = target_path.read_text()
source_values = {}
for line in source.splitlines():
    match = re.match(r"^(?:# )?(CONFIG_[A-Za-z0-9_]+)(?:=(.*)| is not set)$", line)
    if match and (match.group(1).startswith("CONFIG_USB")
                  or match.group(1) == "CONFIG_PHY_MTK_TPHY"
                  or re.match(r"CONFIG_(EXT[34]_|JBD2|FS_MBCACHE|FUSE_FS|CUSE|V?FAT_|EXFAT_)", match.group(1))
                  or match.group(1) in {
                      "CONFIG_SCSI", "CONFIG_SCSI_DMA",
                      "CONFIG_SCSI_PROC_FS", "CONFIG_BLK_DEV_SD",
                  }):
        source_values[match.group(1)] = line
keys = set(source_values)
merged = []
seen = set()
for line in target.splitlines():
    match = re.match(r"^(?:# )?(CONFIG_[A-Za-z0-9_]+)", line)
    if match and match.group(1) in keys:
        key = match.group(1)
        merged.append(source_values.get(key, "# " + key + " is not set"))
        seen.add(key)
    else:
        merged.append(line)
for key in sorted(keys - seen):
    merged.append(source_values[key])
target_path.write_text("\n".join(merged) + "\n")
PY
grep -q '^CONFIG_RALINK_BUILTIN_DTB_NAME="wr1200js"$' \
  padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config
grep -q '^CONFIG_FIRST_IF_MT7603E=y$' \
  padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config
grep -q '^CONFIG_RT_SECOND_IF_MT7612E=y$' \
  padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config
grep -q '^CONFIG_RT_FIRST_IF_RF_OFFSET=0x0$' \
  padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config
grep -q '^CONFIG_RT_SECOND_IF_RF_OFFSET=0x8000$' \
  padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config
python3 - <<'PY'
from pathlib import Path
path = Path("padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config")
lines = path.read_text().splitlines()
values = {
    "CONFIG_IP_SET": "m",
    "CONFIG_IP_SET_BITMAP_IP": "m",
    "CONFIG_IP_SET_BITMAP_PORT": "m",
    "CONFIG_IP_SET_HASH_IP": "m",
    "CONFIG_IP_SET_HASH_IPPORT": "m",
    "CONFIG_IP_SET_HASH_IPPORTIP": "m",
    "CONFIG_IP_SET_HASH_IPPORTNET": "m",
    "CONFIG_IP_SET_HASH_NET": "m",
    "CONFIG_IP_SET_HASH_NETPORT": "m",
    "CONFIG_IFB": "m",
    "CONFIG_IMQ": "m",
    "CONFIG_IMQ_BEHAVIOR_AB": "y",
    "CONFIG_NETFILTER_XT_TARGET_IMQ": "m",
}
if "CONFIG_FIRMWARE_INCLUDE_ZRAM=y" in Path(".internal/firmware/boards/profiles/wr1200js.config").read_text().splitlines():
    values.update({"CONFIG_ZSMALLOC": "y", "CONFIG_ZRAM": "m"})
if "CONFIG_FIRMWARE_INCLUDE_USBIP=y" in Path(".internal/firmware/boards/profiles/wr1200js.config").read_text().splitlines():
    values.update({"CONFIG_USBIP_CORE": "m", "CONFIG_USBIP_HOST": "m",
                   "CONFIG_USBIP_VHCI_HCD": "m"})
if "CONFIG_FIRMWARE_INCLUDE_AMNEZIAWG=y" in Path(".internal/firmware/boards/profiles/wr1200js.config").read_text().splitlines():
    values.update({"CONFIG_AMNEZIAWG": "m"})
for key, value in values.items():
    lines = [line for line in lines if not line.startswith(key + "=")
             and line != "# " + key + " is not set"]
    lines.append(key + "=" + value)
path.write_text("\n".join(lines) + "\n")
PY
python3 - <<'PY'
from pathlib import Path
import os
import re
config = Path("padavan-4.4/trunk/configs/templates/WR1200JS.config")
# The corresponding source hook is applied after toolchain extraction.
baseline = config.read_text()
if 'CONFIG_FIRMWARE_INCLUDE_WR_BAND_STEERING' in baseline:
    raise SystemExit('Unexpected existing WR steering template selector')
config.write_text(baseline + '\n# CONFIG_FIRMWARE_INCLUDE_WR_BAND_STEERING is not set\n')
source = Path(".internal/firmware/boards/profiles/wr1200js.config").read_text().splitlines()
text = config.read_text().splitlines()
desired = {}
enabled_requests = set()
for line in source:
    match = re.match(r"^(#\s*)?(CONFIG_FIRMWARE_[A-Za-z0-9_]+)=(.*)$", line)
    if match:
        key, value = match.group(2), match.group(3)
        value = "n" if match.group(1) else value
        desired[key] = value
        if value == "y":
            enabled_requests.add(key)
# Aliases verified against the pinned target Makefiles.
aliases = {
    "CONFIG_FIRMWARE_INCLUDE_SHORTCUT_FE": "CONFIG_FIRMWARE_INCLUDE_SFE",
}
for old, new in aliases.items():
    if old in desired:
        desired[new] = desired[old]
ss_modes = ("CONFIG_FIRMWARE_INCLUDE_SSREDIR",
            "CONFIG_FIRMWARE_INCLUDE_SSLOCAL")
if any(key in desired for key in ss_modes):
    desired["CONFIG_FIRMWARE_INCLUDE_SHADOWSOCKS"] = (
        "y" if any(desired.get(key) == "y" for key in ss_modes) else "n")
# Do not inherit optional services or languages from the target board.
for line in text:
    match = re.match(r"^(?:#\s*)?(CONFIG_FIRMWARE_INCLUDE_[A-Za-z0-9_]+)=", line)
    if match:
        desired.setdefault(match.group(1), "n")
# Keep the destination fork's Ralink/MT7621 board identity.
desired.pop("CONFIG_FIRMWARE_PRODUCT_ID", None)
copied = set()
for index, line in enumerate(text):
    match = re.match(r"^(?:#\s*)?(CONFIG_FIRMWARE_[A-Za-z0-9_]+)(?:=| is not set$)", line)
    if match and match.group(1) in desired:
        key = match.group(1)
        value = desired[key]
        text[index] = ("# " + key + " is not set" if value in ("n", "\"n\"")
                       else key + "=" + value)
        copied.add(key)
mapped_requests = set(aliases) | set(ss_modes)
missing = sorted(enabled_requests - copied - mapped_requests)
Path("unsupported-firmware-options.txt").write_text(
    "\n".join(missing) + ("\n" if missing else "")
)
with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
    summary.write(f"Copied {len(copied)} matching firmware options. "
                  f"{len(missing)} user options need separate ports.\n")
    if missing:
        summary.write("\nOptions without a matching target selector:\n")
        summary.write("\n".join(f"- {key}" for key in missing) + "\n")
config.write_text("\n".join(text) + "\n")
PY
grep -q '^CONFIG_IP_SET=m$' \
  padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config
grep -q '^CONFIG_IFB=m$' \
  padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config
grep -q '^CONFIG_IP_SET_HASH_NET=m$' \
  padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config
grep -q '^CONFIG_IP_SET_HASH_NETPORT=m$' \
  padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config
grep -q '^CONFIG_USB_SUPPORT=y$' \
  padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config
# MT7621 serves USB 2.0 and USB 3.0 ports through xHCI, as in the 3.4 firmware.
for option in USB_XHCI_HCD=m USB_XHCI_MTK=m PHY_MTK_TPHY=y; do
  grep -q "^CONFIG_$option$" \
    padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config
done
grep -q '^CONFIG_USB_EHCI_HCD=m$' \
  padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config
grep -q '^CONFIG_USB_STORAGE=m$' \
  padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config
grep -q '^CONFIG_BLK_DEV_SD=y$' \
  padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config
for option in EXT4_FS=m VFAT_FS=m EXFAT_FS=m FUSE_FS=y; do
  grep -q "^CONFIG_$option$" \
    padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config
done
grep -q '{ "sqm_enable", "0" }' padavan-4.4/trunk/user/shared/defaults.c
mkdir -p padavan-4.4/trunk/linux-4.4.x/arch/mips/boot/dts/ralink
cp -a .internal/firmware/overlay/padavan-4.4/trunk/linux-4.4.x/arch/mips/boot/dts/ralink/wr1200js.dts \
  padavan-4.4/trunk/linux-4.4.x/arch/mips/boot/dts/ralink/
cp -a .internal/firmware/overlay/padavan-4.4/trunk/linux-4.4.x/arch/mips/boot/dts/ralink/mt7621-spi-16m-wr1200js-layout.dtsi \
  padavan-4.4/trunk/linux-4.4.x/arch/mips/boot/dts/ralink/
for node in xhci u3phy1; do
  grep -A1 "^&$node {" \
    padavan-4.4/trunk/linux-4.4.x/arch/mips/boot/dts/ralink/wr1200js.dts | grep -q 'status = "okay"'
done
grep -q 'mt7621-spi-16m-wr1200js-layout.dtsi' \
  padavan-4.4/trunk/linux-4.4.x/arch/mips/boot/dts/ralink/wr1200js.dts \
  || sed -i 's/#include "mt7621-spi-16m-layout.dtsi"/#include "mt7621-spi-16m-wr1200js-layout.dtsi"/' \
    padavan-4.4/trunk/linux-4.4.x/arch/mips/boot/dts/ralink/wr1200js.dts
grep -q 'firmware.*0xf70000' \
  padavan-4.4/trunk/linux-4.4.x/arch/mips/boot/dts/ralink/mt7621-spi-16m-wr1200js-layout.dtsi
grep -q 'WR1200JS' padavan-4.4/trunk/configs/boards/WR1200JS/board.mk
grep -q 'CONFIG_RALINK_BUILTIN_DTB_NAME="wr1200js"' \
  padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config
