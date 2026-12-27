#!/usr/bin/env bash
# Compile the staged RT3883 kernel and record what the image will need.
#   build-kernel.sh <padavan tree> <new output directory>
set -euo pipefail

sdk=$(realpath "${1:?Usage: build-kernel.sh TREE NEW_OUTPUT}")
output=$(realpath -m "${2:?Output directory is required}")
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
kernel="$sdk/trunk/linux-4.4.x"
cross="$sdk/toolchain/toolchain-mipsel/bin/mipsel-linux-uclibc-"
mkdir -- "$output"
kmake() { make -C "$kernel" ARCH=mips CROSS_COMPILE="$cross" CC="ccache ${cross}gcc" "$@"; }

kmake olddefconfig 2>&1 | tee "$output/kconfig.log"
cp "$kernel/.config" "$output/kernel.effective.config"
python3 "$repo/tools/rt3883/kernel.py" check "$sdk/trunk/configs/boards/WR1200JS/kernel-4.4.x.config" \
  "$kernel/.config" --output "$output/kernel-parity.json"
kmake -j"$(nproc)" -k vmlinux modules 2>&1 | tee "$output/build.log"

dtb="$kernel/arch/mips/boot/dts/ralink/rt3883-rt-n56u.dtb"
dtc -q -I dtb -O dts "$dtb" > "$output/board.decoded.dts"
for node in ethernet@10100000 wmac@10180000 pci@10140000 usb@101c0000 usb@101c1000; do
  test "$(fdtget "$dtb" "/$node" status)" = okay
done
test "$(fdtget -t x "$dtb" /flash@1c000000/partition@50000 reg)" = "50000 790000"

module=$(find "$kernel/drivers/net/wireless/mediatek/rt3883" -name rt3090_ap.ko)
test -s "$module"
"${cross}nm" "$kernel/vmlinux" > "$output/vmlinux.symbols"
for symbol in mi_mini_radio_attach mi_mini_factory_read BndStrg_MsgHandle BndStrg_IsClientStay \
  rt3883_pci_probe rt3883_fe_reset rtl8367_init smi_write; do
  grep -Eq " [TtDd] $symbol$" "$output/vmlinux.symbols" || { echo "vmlinux lacks $symbol" >&2; exit 1; }
done
"${cross}nm" "$module" > "$output/rt3090_ap.symbols"
grep -Eq " T BndStrg_MsgHandle$" "$output/rt3090_ap.symbols"
grep -Eq " U mi_mini_factory_read$" "$output/rt3090_ap.symbols"
"${cross}objcopy" -O binary -j .modinfo "$module" "$output/modinfo.bin"
tr '\0' '\n' < "$output/modinfo.bin" | tee "$output/rt3090_ap.modinfo"
grep -q '^alias=pci:v00001814d00003091' "$output/rt3090_ap.modinfo"
rm "$output/modinfo.bin"

"${cross}objcopy" -O binary "$kernel/vmlinux" "$output/vmlinux.bin"
cp "$module" "$output/rt3090_ap.ko"
"${cross}strip" --strip-unneeded "$output/rt3090_ap.ko"
python3 - "$output" <<'PY'
import json
import lzma
import sys
from pathlib import Path

output = Path(sys.argv[1])
report = {"limit": 0x790000}
for name, kind in (("vmlinux.bin", lzma.FORMAT_ALONE), ("rt3090_ap.ko", lzma.FORMAT_XZ)):
    data = (output / name).read_bytes()
    report[name] = {"size": len(data), "compressed": len(lzma.compress(data, format=kind, preset=9))}
(output / "sizes.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report, indent=2))
PY
rm "$output/vmlinux.bin" "$output/vmlinux.symbols"
echo "PASS: the RT3883 kernel, both radio drivers and the device tree compile"
