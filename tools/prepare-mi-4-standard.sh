#!/usr/bin/env bash
# Stage the MI-4 Standard profile in a dedicated, unbuilt SDK checkout.
set -euo pipefail

sdk=$(realpath "${1:?Usage: prepare-mi-4-standard.sh SDK}")
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$repo"
python3 tools/check-mi-4-board.py "$sdk"

if [ -e "$sdk/trunk/.config" ]; then
    echo "Expected a clean SDK without trunk/.config: $sdk" >&2
    exit 1
fi

# Use the model-specific Standard package template listed in boards.json.
install -m 0644 configs.build/mi-4.config "$sdk/trunk/.config"

kernel="$sdk/trunk/linux-4.4.x"
board_config="$sdk/trunk/configs/boards/MI-4/kernel-4.4.x.config"
# The SDK's FULLCONENAT target consumes the conntrack event notifier.
if grep -Eq '^CONFIG_NETFILTER_XT_TARGET_FULLCONENAT=(y|m)$' "$board_config"; then
    bash "$kernel/scripts/config" --file "$board_config" --enable NF_CONNTRACK_EVENTS
fi
bash tools/mt7612e-wnm.sh prepare "$kernel"
# The shared userspace preparation applies the KVR source transform once.
echo "Prepared the MI-4 Standard package profile and 5 GHz WNM sources"
