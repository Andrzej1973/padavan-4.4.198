#!/usr/bin/env bash
# Stage the MI-4 SQM variant in a dedicated, unbuilt SDK checkout.
set -euo pipefail

sdk=$(realpath "${1:?Usage: prepare-mi-4-sqm.sh SDK}")
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$repo"
bash tools/prepare-mi-4-standard.sh "$sdk"
port=overlay/padavan-4.4/ports/sqm
python3 "$port/prepare-lifecycle.py" "$sdk"
python3 "$port/prepare-web.py" "$sdk"
python3 "$port/prepare-packaging.py" "$sdk" --board MI-4
python3 overlay/padavan-4.4/ports/qos/prepare-packaging.py "$sdk"
python3 tools/check-cake-default.py "$sdk"
grep -Fxq 'CONFIG_FIRMWARE_INCLUDE_SQM=n' "$sdk/trunk/.config"
sed -i 's/^CONFIG_FIRMWARE_INCLUDE_SQM=n$/CONFIG_FIRMWARE_INCLUDE_SQM=y/' "$sdk/trunk/.config"
echo "Prepared the MI-4 SQM profile with factory OFF"
