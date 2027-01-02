#!/usr/bin/env bash
# Build one profile of a bound recipient board and collect its verified image.
set -euo pipefail

board=${1:?Usage: build.sh PRODUCT PROFILE NEW_OUTPUT}
profile=${2:?Profile is required}
output=$(realpath -m "${3:?Output directory is required}")
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../../.." && pwd)
cd "$repo"
get() { python3 tools/recipient/registry.py --get "$board" "$1"; }
sdk="$repo/padavan-4.4"
trunk="$sdk/trunk"
romfs="$trunk/romfs"
kernel="$trunk/linux-4.4.x"
toolchain="$sdk/toolchain/toolchain-mipsel"
cross="$toolchain/bin/mipsel-linux-uclibc-"
test -x "${cross}gcc"
mkdir -- "$output"
soc=$(get soc)
make_options=()
# The switch code of rc and httpd; the MT7620 and MT7628 kernels serve it without the RAETH driver.
if [ "$soc" = MT7620 ] || [ "$soc" = MT7628 ]; then make_options+=(CONFIG_RAETH_ESW=y); fi

cp "$trunk/configs/templates/$board.config" "$trunk/.config"
printf 'CONFIG_CROSS_COMPILER_ROOT=%s\nCONFIG_TOOLCHAIN=mipsel-linux-uclibc\nCONFIG_CCACHE=y\n' \
  "$toolchain" >> "$trunk/.config"
grep -Fxq "CONFIG_FIRMWARE_PRODUCT_ID=\"$board\"" "$trunk/.config"

# The shared WR1200JS preparation already installed the USB media policy.
if ! grep -Fxq '# Classic USB media policy' "$trunk/configure"; then
  echo "Missing Classic USB media policy from shared preparation" >&2
  exit 1
fi
# The IoT source guards read the effective kernel configuration.
make -C "$trunk" config
python3 tools/verify-manual-config.py --board "$board" --requested firmware-requested.config \
  --effective "$trunk/.config" --report firmware-config-validation.json \
  --output "$output/firmware-config-checks.json"
make -C "$kernel" ARCH=mips CROSS_COMPILE="$cross" olddefconfig

if [ "$profile" = IoT ]; then
  for source in rc http control; do
    python3 -B "tools/iot/prepare-$source.py" "$sdk" --board "$board"
  done
  python3 -B tools/iot/prepare-runtime.py "$sdk" --board "$board" --native-trunk "$trunk"
  python3 -B tools/iot/prepare-iappd-policy-source.py "$sdk" --board "$board"
  python3 - "$sdk/iot-runtime-source.json" "$board" "$trunk/user/rc/Makefile" <<'PY'
import json
import sys
from pathlib import Path

report = json.loads(Path(sys.argv[1]).read_text())
if report.get("board") != sys.argv[2] or not all(
        report.get(key) is True for key in ("configuration_snapshot_verified", "configuration_flash_readback_verified")):
    raise SystemExit("The native configuration snapshot or flash readback source is not verified")
# Keep the staged RC inspectable until the SDK's final romfs.post strip.
makefile = Path(sys.argv[3])
text = makefile.read_text()
for old, new in (("\t$(STRIP) $(EXEC)\n", ""),
                 ("\t$(ROMFSINST) /sbin/$(EXEC)\n", "\t$(ROMFSINST) -S /sbin/$(EXEC)\n")):
    if text.count(old) != 1:
        raise SystemExit("Unexpected RC install recipe")
    text = text.replace(old, new, 1)
makefile.write_text(text)
PY
fi
if [ "${RECIPIENT_PREPARE_ONLY:-false}" = true ]; then
  # Fast gate before the full compilation: effective kernel options and device tree.
  make -C "$kernel" ARCH=mips CROSS_COMPILE="$cross" dtbs
fi

export SOURCE_DATE_EPOCH="${WR_FIRMWARE_EPOCH:?The WR1200JS recipe sets the source epoch}"
if [ "${RECIPIENT_PREPARE_ONLY:-false}" != true ]; then
  make -C "$trunk" "${make_options[@]}" dep tools linux libc_only libs_only user_only romfs.subdirs modules_install \
    2>&1 | tee "$output/build.log"
fi
dtb="$kernel/arch/mips/boot/dts/ralink/$(get dts).dtb"
test "$(fdtget "$dtb" / model)" = "$(get model)"
dtc -q -I dtb -O dts "$dtb" > "$output/board.decoded.dts"
if [ "$soc" = MT7620 ]; then
  python3 tools/mt7620/kernel.py check "$trunk/configs/boards/WR1200JS/kernel-4.4.x.config" "$kernel/.config" \
    --board "$board" --profile "$profile" --output "$output/kernel-parity.json"
  flash=spi@b00
  if [ "$(get nand)" = True ]; then flash=nand@810; fi
  nodes=("palmbus@10000000/$flash" ethernet@10100000 gsw@10110000 wmac@10180000 usb@101c0000 usb@101c1000)
  if [ "$(get radio_5g)" != none ]; then nodes+=(pcie@10140000); fi
  for node in "${nodes[@]}"; do
    test "$(fdtget "$dtb" "/$node" status)" = okay || { echo "The device tree leaves $node disabled" >&2; exit 1; }
  done
elif [ "$soc" = MT7628 ]; then
  python3 tools/mt7628/kernel.py check "$trunk/configs/boards/WR1200JS/kernel-4.4.x.config" "$kernel/.config" \
    --board "$board" --profile "$profile" --output "$output/kernel-parity.json"
  nodes=(palmbus@10000000/spi@b00 ethernet@10100000 esw@10110000 wmac@10300000)
  # The 5 GHz radio is the only PCIe device that these boards can have.
  if [ "$(get radio_5g)" != none ]; then nodes+=(pcie@10140000); fi
  for node in "${nodes[@]}"; do
    test "$(fdtget "$dtb" "/$node" status)" = okay || { echo "The device tree leaves $node disabled" >&2; exit 1; }
  done
elif [ "$soc" = RT3883 ]; then
  optimization=()
  # SDK configure can drop this Builder-only selector from trunk/.config.
  requested_config=$(get config)
  test -r "$requested_config"
  if grep -Fxq 'CONFIG_CC_OPTIMIZE_FOR_SIZE=y' "$requested_config"; then
    optimization+=(--optimize-for-size)
  fi
  python3 tools/rt3883/kernel.py check "$trunk/configs/boards/WR1200JS/kernel-4.4.x.config" "$kernel/.config" \
    --output "$output/kernel-parity.json" "${optimization[@]}"
  for node in ethernet@10100000 wmac@10180000 pci@10140000 usb@101c0000 usb@101c1000; do
    test "$(fdtget "$dtb" "/$node" status)" = okay || { echo "The device tree leaves $node disabled" >&2; exit 1; }
  done
else
  if [ "$board" = K2P ]; then python3 tools/prepare-k2p.py "$dtb" --verify-dtb; fi
  python3 tools/recipient/check-kernel.py "$sdk" --board "$board" --profile "$profile" \
    --output "$output/kernel-parity.json"
fi
if [ "${RECIPIENT_PREPARE_ONLY:-false}" = true ]; then
  exit 0
fi

if [ "$(get usb_ports)" = 0 ]; then
  python3 tools/prepare-usbless-romfs.py "$trunk"
fi
if [ "$profile" = IoT ]; then
  IOT_R4_DRIVER_ONLY=true IOT_SOURCES_PREPARED=true IOT_PORT_BOARD="$board" \
    IOT_R4_SDK="$sdk" IOT_R4_TOOLCHAIN="$toolchain" IOT_CANDIDATE_VARIANT=peer82 \
    CANDIDATE_SCOPE=iot CANDIDATE_SHA="$GITHUB_SHA" IOT_PACKAGE_ONLY=true IOT_CHECKED_FW_RELOAD=true \
    bash tools/iot/ci-compile-merged-candidate.sh 2>&1 | tee "$output/iot-driver.log"
  radio="$repo/iot-merged-driver-results/ra2-no-host-module"
  target=$(find "$romfs/lib/modules" -type f -name mt76x3_ap.ko -print)
  test -s "$target"
  install -m "$(stat -c %a "$target")" "$radio/mt76x3_ap-ra2-no-host.ko" "$target"
  bash tools/stage-mi-4-iot-romfs.sh "$sdk" "${cross}nm" "$output/iot-classic.json" "$radio" "$board"
fi
if [ "$soc" = MT7620 ]; then
  bash tools/mt7620/image.sh install "$board" "$sdk" "$cross"
elif [ "$soc" = MT7628 ]; then
  bash tools/mt7628/image.sh install "$board" "$sdk" "$cross"
fi
make -C "$trunk" "${make_options[@]}" romfs.post image 2>&1 | tee "$output/image.log"

if [ "$(get linux)" = 4.4.302 ]; then
  python3 tools/check-kernel-modules.py "$trunk" 4.4.302 --report "$output/kernel-modules.json"
fi

for media in 'UVC USB_VIDEO_CLASS uvcvideo.ko' 'AUDIO SND_USB_AUDIO snd-usb-audio.ko'; do
  read -r feature symbol module <<< "$media"
  module_path=$(find "$romfs/lib/modules" -type f -name "$module" -print -quit)
  if grep -Fxq 'CONFIG_FIRMWARE_ENABLE_USB=y' "$trunk/.config" &&
     grep -Fxq "CONFIG_FIRMWARE_INCLUDE_${feature}=y" "$trunk/.config"; then
    grep -Fxq "CONFIG_${symbol}=m" "$kernel/.config"
    test -s "$module_path"
  else
    if grep -Eq "^CONFIG_${symbol}=(y|m)$" "$kernel/.config" || [ -n "$module_path" ]; then
      echo "$board $profile has unexpected USB media support: $symbol" >&2
      exit 1
    fi
  fi
done

# The same image checks that WR1200JS passes, bound to this board.
TOOLCHAIN_VARIANT=ssp python3 .internal/build-engine/prepare/recipient_recipe.py verify --board "$board" --profile "$profile"
if [ "$soc" = MT7620 ]; then
  bash tools/mt7620/image.sh verify "$board" "$sdk" "$cross" "$output"
elif [ "$soc" = MT7628 ]; then
  bash tools/mt7628/image.sh verify "$board" "$sdk" "$cross" "$output"
elif [ "$soc" = RT3883 ]; then
  bash tools/rt3883/image.sh "$sdk" "$cross" "$output"
fi

shopt -s nullglob
images=("$trunk/images/${board}"_*.trx)
test "${#images[@]}" -eq 1
if [ "$(get radio_5g)" = MT7615D ]; then
  # The module of both bands with the radio profile and power tables of the board.
  test "$(find "$romfs/lib/modules" -type f -name mt_7615e.ko | wc -l)" -eq 1
  for file in l1profile.dat SingleSKU_mt7615e-sku.dat SingleSKU_mt7615e-sku-bf.dat; do
    cmp -- "$trunk/configs/boards/$board/$file" "$romfs/etc_ro/Wireless/$file"
  done
fi
python3 tools/verify-rt-ac1200gu-image.py "${images[0]}" "$romfs" --model "$board" \
  --unsquashfs "$trunk/tools/mksquashfs_xz/unsquashfs" > "$output/image.json"
python3 .internal/firmware/overlay/padavan-4.4/ports/iperf3/verify-image.py "$trunk" "$output/iperf3-image-checks.json" \
  --requested firmware-requested.config
python3 tools/wan-port/verify-web-image.py "$romfs/www" --output "$output/wan-web-image.json"
if grep -Fxq 'CONFIG_FIRMWARE_INCLUDE_WPAD=y' "$trunk/.config"; then
  python3 .internal/firmware/overlay/padavan-4.4/scripts/verify-wpad.py "$trunk" "$output/wpad-image.json"
fi
if [ "$(get radio_5g)" = MT7610E ]; then
  python3 tools/prepare-mt7610-web.py verify "$sdk"
fi
if [ "$(get usb_ports)" != 0 ] && [[ "$(get excluded)" != *"'USBIP'"* ]]; then
  python3 tools/usbip/verify-settings-image.py "$sdk" --output "$output/usbip-settings.json"
fi
# Boards with one radio have no Band Steering.
if [[ "$(get excluded)" != *"'WR_BAND_STEERING'"* ]]; then cp firmware-steering-status-image.json "$output/steering-status.json"; fi
# The RT3883 drivers have no 802.11k/v/r, the MT7620 has them on 5 GHz only.
if [ "$soc" != RT3883 ] && [ "$(get radio_5g)" != none ]; then cp wifi-5g-wnm-image.json "$output/"; fi
if [ "$soc" = MT7621 ]; then cp wifi-kvr-image.json "$output/"; fi
cp "$sdk/shared-service-versions.json" "$output/"
python3 tools/verify-zram-image.py "$sdk" | tee "$output/zram-image-checks.txt"
python3 tools/check-target-busybox.py "$sdk" --model "$board" \
  --config-report firmware-config-validation.json \
  --requested-config firmware-requested.config \
  --wpad-report "$output/wpad-image.json" \
  --zram-report "$output/zram-image-checks.txt" \
  --output "$output/target-busybox-audit.json"
cp firmware-requested.config firmware-config-validation.json "$output/"
if [ "$profile" = SQM ]; then
  cp cake-image-checks.json "$output/cake-image.json"
fi
cp "$trunk/.config" "$output/firmware.effective.config"
cp "$kernel/.config" "$output/kernel.effective.config"
cp toolchain-sha256.txt recipient-binding.json "$output/"
if [ "$(get image_format)" = tplink-v3 ]; then
  if ! grep -Fxq 'CONFIG_KALLSYMS=y' "$kernel/.config"; then
    # Names for the addresses of a crash log.
    cp "$kernel/System.map" "$output/System.map.txt"
  fi
  # This bootloader does not start the TRX, so the output has only its own images.
  firmware=("$(basename "${images[0]}" .trx).bin" tp_recovery.bin)
  python3 tools/mt7628/tplink_image.py build --board "$board" "${images[0]}" "${firmware[@]/#/$output/}" \
    --audit "$output/image.json" --output "$output/tplink-image.json"
else
  firmware=("$(basename "${images[0]}")")
  if [ "${R4CM_BREED_CANDIDATE:-false}" = true ]; then
    firmware=("MI-4C-Breed-${profile}-${GITHUB_SHA:0:8}-untested.trx")
    printf '%s\n' 'Xiaomi Mi Router 4C (R4CM) — Breed candidate' \
      'NOT TESTED ON HARDWARE. Candidate layout: Factory 0x40000, firmware 0x50000, limit 0xf70000.' \
      'For technical validation only. The stock Xiaomi updater requires the separate stock image.' \
      > "$output/Breed-NOT-TESTED-ON-HARDWARE.txt"
  fi
  cp "${images[0]}" "$output/${firmware[0]}"
fi
printf 'revision=%s\nboard=%s\nprofile=%s\nsdk=%s\ndonor=%s\n' "$GITHUB_SHA" "$board" "$profile" \
  "$(git -C "$sdk" rev-parse HEAD)" "$(git -C amnezia-source rev-parse HEAD)" > "$output/build.txt"
if [ "${R4CM_BREED_CANDIDATE:-false}" = true ]; then
  printf '%s\n' 'bootloader=breed' 'hardware_status=untested' >> "$output/build.txt"
fi
(
  cd "$output"
  sha256sum -- "${firmware[@]}" firmware.effective.config kernel.effective.config \
    firmware-requested.config firmware-config-validation.json firmware-config-checks.json \
    target-busybox-audit.json > SHA256SUMS
  sha256sum -c SHA256SUMS
)
