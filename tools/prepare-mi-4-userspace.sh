#!/usr/bin/env bash
# Apply shared release package recipes to the R4 integration build.
set -euo pipefail

sdk=$(realpath "${1:?Usage: prepare-mi-4-userspace.sh SDK DONOR}")
donor=$(realpath "${2:?Pinned package donor required}")
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$repo"
config="$sdk/trunk/.config"
overlay=overlay/padavan-4.4
grep -Fxq 'CONFIG_FIRMWARE_PRODUCT_ID="MI-4"' "$config"

python3 "$overlay/scripts/add-amneziawg.py" "$sdk" "$donor"
python3 "$overlay/scripts/prepare-openssl35.py" "$sdk" "$donor"
python3 "$overlay/scripts/prepare-quic.py" "$sdk" "$donor"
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
python3 "$overlay/ports/stubby/integrate-build.py" "$sdk" --config "$config"
python3 "$overlay/ports/privoxy/integrate-port.py" "$sdk" --config "$config"
python3 "$overlay/ports/doh/integrate-port.py" "$sdk" --config "$config"
python3 tools/prepare-cron-status.py "$sdk"
python3 tools/prepare-discovery-status.py "$sdk"
python3 tools/zapret2/prepare-package.py "$sdk" --config "$config"
echo "Prepared shared R4 package recipes"
