#!/usr/bin/env bash
# Apply shared Classic package recipes to an explicitly selected board.
set -euo pipefail

sdk=$(realpath "${1:?Usage: prepare-classic-userspace.sh SDK DONOR BOARD}")
donor=$(realpath "${2:?Pinned package donor required}")
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$repo"
config="$sdk/trunk/.config"
overlay=overlay/padavan-4.4
board=${3:?Board product ID required}
case "$board" in MI-4|RT-AC1200GU|SNR-ME1|MI-R3Gv2) ;; *) exit 2 ;; esac
grep -Fxq "CONFIG_FIRMWARE_PRODUCT_ID=\"$board\"" "$config"

python3 "$overlay/scripts/add-amneziawg.py" "$sdk" "$donor"
python3 "$overlay/scripts/prepare-openssl35.py" "$sdk" "$donor" --archive sources/archives/openssl-3.5.10.tar.gz
python3 "$overlay/scripts/prepare-quic.py" "$sdk" "$donor" --source-lock sources.lock.json
python3 tools/prepare-inadyn.py "$sdk" --source-lock sources.lock.json
python3 tools/prepare-security-sources.py "$sdk"
python3 tools/prepare-miniupnpd.py "$sdk"
for script in add-amneziawg-nvram add-amneziawg-lifecycle add-amneziawg-firewall \
    add-amneziawg-web-capabilities add-amneziawg-web-actions add-amneziawg-web-assets \
    add-amneziawg-vpn-labels add-amneziawg-pages localize-wireguard-page \
    localize-inherited-dicts add-lua-selector add-fs-tools-selector add-tproxy-selector; do
    python3 "$overlay/scripts/$script.py" "$sdk"
done

install -D -m 0644 "$overlay/trunk/libs/libqrencode/Makefile" "$sdk/trunk/libs/libqrencode/Makefile"
python3 "$overlay/scripts/add-qrencode.py" "$sdk"
install -D -m 0644 "$overlay/trunk/user/ndisc6/Makefile" "$sdk/trunk/user/ndisc6/Makefile"
python3 "$overlay/scripts/add-ndisc6.py" "$sdk"
install -m 0644 "$overlay/trunk/user/ntfs-3g/Makefile" "$sdk/trunk/user/ntfs-3g/Makefile"
install -m 0644 "$overlay/trunk/user/rp-l2tp/Makefile" "$sdk/trunk/user/rp-l2tp/Makefile"
python3 "$overlay/scripts/integrate-dnsmasq-regex.py" "$sdk" "$donor"
python3 "$overlay/scripts/harden-zerotier-lifecycle.py" "$sdk"
python3 "$overlay/ports/zerotier/prepare-ui-lifecycle.py" "$sdk"
python3 "$overlay/ports/zerotier/prepare-build.py" "$sdk" --prepare-script tools/prepare-zerotier-source.py
python3 "$overlay/scripts/fix-web-event-masks.py" "$sdk"
python3 tools/prepare-wifi-kvr-config.py "$sdk"
python3 "$overlay/ports/stubby/integrate-build.py" "$sdk" --config "$config"
python3 "$overlay/ports/privoxy/integrate-port.py" "$sdk" --config "$config"
pcre_dir="$sdk/trunk/libs/libpcre2"
grep -Fxq 'SRC_NAME = pcre2-10.49' "$pcre_dir/Makefile"
sed -i -e 's/pcre2-10[.]49/pcre2-10.50/g' \
  -e 's/^SRC_SHA256 = .*/SRC_SHA256 = 7fab184d17d8f24f52deb4eb3782af7484541913cbc75295c5d292b1cf9e1a1d/' "$pcre_dir/Makefile"
cp sources/archives/pcre2-10.50.tar.bz2 "$pcre_dir/"
make -C "$pcre_dir" download_test
python3 "$overlay/ports/doh/integrate-port.py" "$sdk" --config "$config" --upstream-candidate
python3 tools/prepare-cron-status.py "$sdk"
python3 tools/prepare-discovery-status.py "$sdk"
python3 tools/zapret2/prepare-package.py "$sdk" --config "$config"
echo "Prepared shared Classic package recipes for $board"
