#!/usr/bin/env bash
# Package the built MI-4 Standard tree using the pinned SDK vendor recipe.
set -euo pipefail

sdk=$(realpath "${1:?Usage: package-mi-4-standard.sh SDK NEW_OUTPUT NM}")
output=$(realpath -m "${2:?Output directory is required}")
nm=$(realpath "${3:?Target nm is required}")
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
trunk="$sdk/trunk"
romfs="$trunk/romfs"
kernel="$trunk/linux-4.4.x"

grep -Fxq 'CONFIG_FIRMWARE_PRODUCT_ID="MI-4"' "$trunk/.config"
if grep -Eq '^CONFIG_FIRMWARE_INCLUDE_SQM=(y|m)$' "$trunk/.config" ||
    grep -Eq '^CONFIG_NET_SCH_CAKE=(y|m)$' "$kernel/.config"; then
    echo "Expected the Standard profile without CAKE/SQM" >&2
    exit 1
fi
grep -Fxq 'CONFIG_RALINK_BUILTIN_DTB_NAME="mi-4"' "$kernel/.config"
grep -Fxq 'CONFIG_MTD_NAND_MTK=y' "$kernel/.config"
test -s "$kernel/vmlinux"
test -x "$romfs/usr/sbin/httpd"
test -s "$romfs/www/index.asp"
test ! -e "$romfs/www/Advanced_IoT_Content.asp"
test ! -e "$romfs/www/Advanced_SQM.asp"
test ! -e "$romfs/usr/lib/sqm/run.sh"
test -z "$(find "$romfs/lib/modules" -name sch_cake.ko -print -quit)"
mkdir -- "$output"
make -C "$trunk" IMAGEDIR="$output" romfs.post 2>&1 | tee "$output/romfs.log"
make -C "$trunk" IMAGEDIR="$output" image 2>&1 | tee "$output/image.log"

shopt -s nullglob
images=("$output"/MI-4_*.trx)
test "${#images[@]}" -eq 1
python3 "$repo/tools/verify-r4-image.py" "${images[0]}" --romfs "$romfs" > "$output/image.json"
module=$(find "$romfs/lib/modules" -name mt76x2_ap.ko -type f -print)
test -s "$module"
bash "$repo/tools/mt7612e-wnm.sh" verify "$nm" "$module" > "$output/wnm.txt"
cp "$trunk/.config" "$output/firmware.effective.config"
cp "$kernel/.config" "$output/kernel.effective.config"
