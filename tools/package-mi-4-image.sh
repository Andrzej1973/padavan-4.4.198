#!/usr/bin/env bash
# Package the built MI-4 profile using the pinned SDK vendor recipe.
set -euo pipefail

sdk=$(realpath "${1:?Usage: package-mi-4-image.sh SDK NEW_OUTPUT NM PROFILE DONOR_SHA TOOLCHAIN_RECEIPT [IOT_RADIO_EVIDENCE]}")
output=$(realpath -m "${2:?Output directory is required}")
nm=$(realpath "${3:?Target nm is required}")
profile=${4:?Profile is required}
donor_sha=${5:?Package donor SHA is required}
toolchain_receipt=$(realpath "${6:?Toolchain receipt is required}")
sdk_sha=$(git -C "$sdk" rev-parse HEAD)
read -r toolchain_sha _ < "$toolchain_receipt"
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
trunk="$sdk/trunk"
romfs="$trunk/romfs"
kernel="$trunk/linux-4.4.x"

grep -Fxq 'CONFIG_FIRMWARE_PRODUCT_ID="MI-4"' "$trunk/.config"
case "$profile" in
    Standard|IoT)
        if grep -Eq '^CONFIG_FIRMWARE_INCLUDE_SQM=(y|m)$' "$trunk/.config" ||
            grep -Eq '^CONFIG_NET_SCH_CAKE=(y|m)$' "$kernel/.config"; then
            echo "Expected $profile without CAKE/SQM" >&2
            exit 1
        fi
        test ! -e "$romfs/www/Advanced_SQM.asp"
        test ! -e "$romfs/usr/lib/sqm/run.sh"
        test -z "$(find "$romfs/lib/modules" -name sch_cake.ko -print -quit)"
        ;;
    SQM)
        grep -Fxq 'CONFIG_FIRMWARE_INCLUDE_SQM=y' "$trunk/.config"
        grep -Fxq 'CONFIG_NET_SCH_CAKE=m' "$kernel/.config"
        test -x "$romfs/bin/tc"
        cake_module=$(find "$romfs/lib/modules" -type f -name sch_cake.ko -print)
        test -s "$cake_module"
        [[ $(modinfo -F vermagic "$cake_module") == 4.4.198* ]]
        readelf -h "$romfs/bin/tc" | grep -q 'Machine:.*MIPS'
        ;;
    *) echo "Unsupported MI-4 profile: $profile" >&2; exit 2 ;;
esac
grep -Fxq 'CONFIG_RALINK_BUILTIN_DTB_NAME="mi-4"' "$kernel/.config"
grep -Fxq 'CONFIG_MTD_NAND_MTK=y' "$kernel/.config"
test -s "$kernel/vmlinux"
test -x "$romfs/usr/sbin/httpd"
test -s "$romfs/www/index.asp"
test ! -e "$romfs/www/Advanced_IoT_Content.asp"
mkdir -- "$output"
if [ "$profile" = IoT ]; then
    bash "$repo/tools/stage-mi-4-iot-romfs.sh" "$sdk" "$nm" "$output/iot-classic.json" \
        "${7:?IoT requires target radio build evidence}"
fi
make -C "$trunk" IMAGEDIR="$output" romfs.post 2>&1 | tee "$output/romfs.log"
python3 "$repo/tools/prepare-usbless-romfs.py" "$trunk" | tee "$output/usbless-romfs.log"
make -C "$trunk" IMAGEDIR="$output" image 2>&1 | tee "$output/image.log"

shopt -s nullglob
images=("$output"/MI-4_*.trx)
test "${#images[@]}" -eq 1
python3 "$repo/tools/verify-r4-image.py" "${images[0]}" --romfs "$romfs" \
    --unsquashfs "$trunk/tools/mksquashfs_xz/unsquashfs" > "$output/image.json"
python3 "$repo/tools/verify-wifi-5g-wnm-image.py" "$sdk" --model MI-4 --nm "$nm" \
    --output "$output/wifi-5g-wnm-image.json"
if [ "$profile" = SQM ]; then
    python3 "$repo/tools/verify-cake-image.py" "$sdk" --model MI-4 --report "$output/cake-image.json"
fi
cp "$trunk/.config" "$output/firmware.effective.config"
cp "$kernel/.config" "$output/kernel.effective.config"
if [ "$profile" = IoT ]; then
    guide="$repo/docs/MI-4-RA2-USER-GUIDE-UK.md"
else
    guide="$repo/docs/MI-4-${profile}-GUIDE.md"
fi
install -m 0644 "$guide" "$output/Інструкція.md"

python3 - "$output" "$(git -C "$repo" rev-parse HEAD)" "$profile" "$sdk_sha" "$donor_sha" "$toolchain_sha" "$romfs" <<'PY'
import hashlib
import json
import re
import sys
from pathlib import Path

output = Path(sys.argv[1])
image = json.loads((output / "image.json").read_text())
inputs = {
    "source_sha": sys.argv[2],
    "base_sha": "1dad304e7511953940d905499c555c296843368b",
    "profile": sys.argv[3],
    "sdk_sha": sys.argv[4],
    "package_donor_sha": sys.argv[5],
    "toolchain_sha256": sys.argv[6],
    "image_sha256": image["sha256"],
}
for name, width in (("sdk_sha", 40), ("package_donor_sha", 40), ("toolchain_sha256", 64)):
    if not re.fullmatch(r"[a-f0-9]{%d}" % width, inputs[name]):
        raise SystemExit("Invalid R4 build provenance: " + name)
for label in ("firmware", "kernel"):
    config = output / f"{label}.effective.config"
    inputs[f"{label}_config_sha256"] = hashlib.sha256(config.read_bytes()).hexdigest()
(output / "build-inputs.json").write_text(json.dumps(inputs, indent=2) + "\n")
if inputs["profile"] == "SQM":
    cake = json.loads((output / "cake-image.json").read_text())
    if cake["board"] != "MI-4" or not all(cake["checks"].values()):
        raise SystemExit("CAKE image checks did not pass")
    cake.update(model="MI-4", profile="SQM", image_sha256=image["sha256"], success=True)
    (output / "profile-audit.json").write_text(json.dumps(cake, indent=2) + "\n")
elif inputs["profile"] == "IoT":
    iot = json.loads((output / "iot-classic.json").read_text())
    if (iot.get("board") != "MI-4" or iot.get("classic_configuration_staged") is not True
            or iot.get("activation_control") is not True or iot.get("classic_navigation_staged") is not True
            or image.get("romfs_entries_verified", 0) <= 0):
        raise SystemExit("IoT image checks did not pass")
    romfs = Path(sys.argv[7])
    expected = {
        "www/Advanced_IoT_Content.asp", "www/classic-iot-config.js",
        "www/classic-iot-navigation.js", "www/state.js",
        "www/EN.dict", "www/UK.dict", "www/RU.dict",
    }
    if iot.get("sha256", {}).keys() != expected:
        raise SystemExit("IoT Classic asset report is incomplete")
    for name, digest in iot["sha256"].items():
        if hashlib.sha256((romfs / name).read_bytes()).hexdigest() != digest:
            raise SystemExit("IoT Classic asset changed after staging: " + name)
    iot["trx_verified"] = True
    iot.update(model="MI-4", profile="IoT", image_sha256=image["sha256"], success=True)
    (output / "profile-audit.json").write_text(json.dumps(iot, indent=2) + "\n")
PY
