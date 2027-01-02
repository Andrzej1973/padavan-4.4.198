#!/usr/bin/env bash
# Check the private IoT request mailbox, its driver candidates and their
# MIPS compilation. Used by .github/workflows/band-steering-abi.yml.
# Run from the repository root. It needs the pinned Padavan tree in source/,
# the SSP toolchain in toolchain/ and an existing abi-results/ directory.
set -euo pipefail

driver=source/trunk/linux-4.4.x/drivers/net/wireless/mediatek/mt76x3
bundle=abi-results/iot-radio-queue-bundle/driver

host_gcc() {
  gcc -std=c11 -Wall -Wextra -Werror -O2 -fsanitize=address,undefined "$@"
}

mips_gcc() {
  "$compiler" -std=c11 -Wall -Wextra -Werror -O2 -mips32r2 -mabi=32 -msoft-float "$@"
}

gcc -std=gnu11 -Wall -Wextra -Werror -O2 -fsanitize=address,undefined -Itools/iot \
  tools/iot/check-control-mailbox.c tools/iot/control-mailbox.c -o abi-results/check-iot-control-mailbox
abi-results/check-iot-control-mailbox | tee abi-results/iot-control-mailbox.txt
gcc -std=gnu11 -Wall -Wextra -Werror -O2 -fsanitize=address,undefined -Itools/iot \
  tools/iot/check-control-channel.c tools/iot/control-mailbox.c -o abi-results/check-iot-control-channel
abi-results/check-iot-control-channel | tee abi-results/iot-control-channel.txt
gcc -std=gnu11 -Wall -Wextra -Werror -O2 -fsanitize=address,undefined -Itools/iot \
  tools/iot/check-rc-shutdown-admission.c -o abi-results/check-iot-rc-shutdown-admission
abi-results/check-iot-rc-shutdown-admission | tee abi-results/iot-rc-shutdown-admission.txt
python3 tools/iot/prepare-status-check.py tools/iot/control-client.c abi-results/iot-status-core.c
host_gcc abi-results/iot-status-core.c -o abi-results/check-iot-status-core
abi-results/check-iot-status-core | tee abi-results/iot-status-core.txt
python3 tools/iot/prepare-dispatch-check.py tools/iot/control-server.c abi-results/iot-dispatch-core.c
host_gcc abi-results/iot-dispatch-core.c -o abi-results/check-iot-dispatch-core
abi-results/check-iot-dispatch-core | tee abi-results/iot-dispatch-core.txt
python3 tools/iot/prepare-dns-disable-check.py tools/iot/restart-controller.inc abi-results/iot-dns-disable-core.c
host_gcc abi-results/iot-dns-disable-core.c -o abi-results/check-iot-dns-disable-core
abi-results/check-iot-dns-disable-core | tee abi-results/iot-dns-disable-core.txt
python3 tools/iot/prepare-mbss-open-check.py \
  "$driver/ap/ap_mbss_inf.c" \
  abi-results/iot-mbss-open-candidate.c abi-results/iot-mbss-open-check.c
python3 tools/iot/prepare-mbss-init-check.py \
  "$driver/ap/ap_mbss.c" \
  abi-results/iot-mbss-init-candidate.c abi-results/iot-mbss-init-check.c
host_gcc abi-results/iot-mbss-init-check.c -o abi-results/check-iot-mbss-init
abi-results/check-iot-mbss-init | tee abi-results/iot-mbss-init.txt
python3 tools/iot/prepare-mbss-close-check.py \
  "$driver/ap/ap_mbss.c" \
  abi-results/iot-mbss-close-candidate.c abi-results/iot-mbss-close-check.c
host_gcc abi-results/iot-mbss-close-check.c -o abi-results/check-iot-mbss-close
abi-results/check-iot-mbss-close | tee abi-results/iot-mbss-close.txt
python3 tools/iot/prepare-mbss-cr-check.py \
  "$driver/ap/ap_mbss.c" \
  abi-results/iot-mbss-cr-candidate.c abi-results/iot-mbss-cr-check.c
host_gcc abi-results/iot-mbss-cr-check.c -o abi-results/check-iot-mbss-cr
abi-results/check-iot-mbss-cr | tee abi-results/iot-mbss-cr.txt
python3 tools/iot/prepare-radio-error-candidates.py \
  "$driver" abi-results/iot-radio-errors
# The selected mt76x3_ap Kbuild compiles the shared mt76x3 source
# with DMA_RESET_SUPPORT and TXRXCR_DEBUG_SUPPORT. Keep the extracted
# recovery fixture aligned with this board path as the source moves.
grep -qx 'CONFIG_MT7603E_RALINK_MT7603E=y' \
  .internal/firmware/overlay/padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config
grep -qx 'CONFIG_MT7603E_RTMP_PCI_SUPPORT=y' \
  .internal/firmware/overlay/padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config
grep -Fq 'EXTRA_CFLAGS += -DMT_PS -DDMA_RESET_SUPPORT -DTXRXCR_DEBUG_SUPPORT' \
  source/trunk/linux-4.4.x/drivers/net/wireless/mediatek/mt76x3_ap/Makefile
for unit in mbss-init mbss-open-state mbss-close mbss-cr mbss-open mbss-abort-open netdev-create beacon-guard dma-idle beacon-recovery beacon-kickout bss-sync pdma-reset-gate; do
  extra=()
  # Unchanged vendor beacon interval comparison is signed/unsigned.
  if [ "$unit" = beacon-recovery ]; then extra=(-Wno-sign-compare); fi
  host_gcc -Itools/iot \
    "${extra[@]}" \
    "abi-results/iot-radio-errors/$unit-check.c" -o "abi-results/check-iot-bundle-$unit"
  "abi-results/check-iot-bundle-$unit" | tee "abi-results/iot-bundle-$unit.txt"
done
python3 tools/iot/prepare-netdev-create-check.py \
  "$driver/os/linux/rt_linux.c" \
  abi-results/iot-netdev-create-candidate.c abi-results/iot-netdev-create-check.c
host_gcc abi-results/iot-netdev-create-check.c -o abi-results/check-iot-netdev-create
abi-results/check-iot-netdev-create | tee abi-results/iot-netdev-create.txt
python3 tools/iot/prepare-dma-idle-check.py \
  "$driver/hw_ctrl/cmm_asic_mt.c" \
  abi-results/iot-dma-idle-candidate.c abi-results/iot-dma-idle-check.c
host_gcc abi-results/iot-dma-idle-check.c -o abi-results/check-iot-dma-idle
abi-results/check-iot-dma-idle | tee abi-results/iot-dma-idle.txt
host_gcc -Itools/iot \
  tools/iot/check-radio-result.c -o abi-results/check-iot-radio-result
abi-results/check-iot-radio-result | tee abi-results/iot-radio-result.txt
python3 tools/iot/prepare-mcu-radio-result.py \
  "$driver" abi-results/iot-mcu-result-candidate
python3 tools/iot/prepare-mcu-result-check.py \
  abi-results/iot-mcu-result-candidate abi-results/iot-mcu-result-check.c
python3 tools/iot/prepare-radio-builder-check.py \
  abi-results/iot-mcu-result-candidate abi-results/iot-radio-builder-check.c
host_gcc abi-results/iot-radio-builder-check.c -o abi-results/check-iot-radio-builder
abi-results/check-iot-radio-builder | tee abi-results/iot-radio-builder.txt
host_gcc -Itools/iot \
  abi-results/iot-mcu-result-check.c -o abi-results/check-iot-mcu-result
abi-results/check-iot-mcu-result | tee abi-results/iot-mcu-result.txt
python3 tools/iot/prepare-mcu-sender-check.py \
  abi-results/iot-mcu-result-candidate abi-results/iot-mcu-sender-check.c
host_gcc abi-results/iot-mcu-sender-check.c -o abi-results/check-iot-mcu-sender
abi-results/check-iot-mcu-sender | tee abi-results/iot-mcu-sender.txt
python3 tools/iot/prepare-mcu-sender-check.py \
  abi-results/iot-mcu-result-candidate abi-results/iot-mcu-dispatch-check.c --with-dispatcher
host_gcc abi-results/iot-mcu-dispatch-check.c -o abi-results/check-iot-mcu-dispatch
abi-results/check-iot-mcu-dispatch | tee abi-results/iot-mcu-dispatch.txt
python3 tools/iot/prepare-mcu-kickout-check.py \
  abi-results/iot-mcu-result-candidate abi-results/iot-mcu-kickout-check.c
host_gcc abi-results/iot-mcu-kickout-check.c -o abi-results/check-iot-mcu-kickout
abi-results/check-iot-mcu-kickout | tee abi-results/iot-mcu-kickout.txt
python3 tools/iot/prepare-control-ring-check.py \
  "$driver" abi-results/iot-control-ring-check.c
# Pinned vendor handler has an unused FREE counter; leave source intact.
gcc -std=c11 -Wall -Wextra -Werror -Wno-unused-but-set-variable -O2 -fsanitize=address,undefined \
  abi-results/iot-control-ring-check.c -o abi-results/check-iot-control-ring
abi-results/check-iot-control-ring | tee abi-results/iot-control-ring.txt
python3 tools/iot/prepare-checked-enqueue.py \
  "$driver" abi-results/iot-checked-enqueue
cat tools/iot/check-checked-enqueue-prefix.inc \
  abi-results/iot-checked-enqueue/checked-enqueue.inc \
  tools/iot/check-checked-enqueue-tail.inc > abi-results/iot-checked-enqueue.c
host_gcc abi-results/iot-checked-enqueue.c -o abi-results/check-iot-checked-enqueue
abi-results/check-iot-checked-enqueue | tee abi-results/iot-checked-enqueue.txt
python3 tools/iot/prepare-queued-composition-check.py \
  abi-results/iot-checked-enqueue abi-results/iot-queued-composition.c
host_gcc -Itools/iot \
  abi-results/iot-queued-composition.c -o abi-results/check-iot-queued-composition
abi-results/check-iot-queued-composition | tee abi-results/iot-queued-composition.txt
host_gcc -Itools/iot \
  tools/iot/check-queued-result.c -o abi-results/check-iot-queued-result
abi-results/check-iot-queued-result | tee abi-results/iot-queued-result.txt
python3 tools/iot/prepare-queue-cleanup.py \
  "$driver" abi-results/iot-queue-cleanup
python3 tools/iot/prepare-queued-composition-check.py \
  abi-results/iot-checked-enqueue abi-results/iot-queued-slices.c \
  --cleanup-candidate abi-results/iot-queue-cleanup
host_gcc -Iabi-results/iot-queue-cleanup/include abi-results/iot-queued-slices.c -o abi-results/check-iot-queued-slices
abi-results/check-iot-queued-slices | tee abi-results/iot-queued-slices.txt
python3 tools/iot/prepare-radio-queue-candidate.py \
  "$driver" abi-results/iot-radio-queue-bundle
python3 tools/iot/audit/audit-full-beacon-locks.py \
  "$driver" \
  "$bundle" \
  abi-results/iot-radio-queue-bundle/manifest.json \
  abi-results/iot-full-beacon-locks.json --expect-full-candidate
python3 tools/iot/prepare-txs-status-check.py \
  "$bundle" abi-results/iot-txs-status.c
host_gcc abi-results/iot-txs-status.c -o abi-results/check-iot-txs-status
abi-results/check-iot-txs-status
python3 tools/iot/prepare-beacon-txs-ledger-check.py \
  "$bundle" abi-results/iot-txs-ledger.c \
  --expect-generation-exhaustion
host_gcc abi-results/iot-txs-ledger.c -o abi-results/check-iot-txs-ledger
abi-results/check-iot-txs-ledger | tee abi-results/iot-txs-ledger.txt
python3 tools/iot/prepare-mbss-registry-check.py "$bundle" abi-results/iot-radio-queue-bundle/stages/radio-errors/mbss-init-check.c abi-results/iot-mbss-registry.c
host_gcc "-I$bundle/include" abi-results/iot-mbss-registry.c -o abi-results/check-iot-mbss-registry
abi-results/check-iot-mbss-registry
python3 tools/iot/prepare-checked-close-check.py \
  "$bundle" abi-results/iot-checked-close.c
host_gcc "-I$bundle/include" \
  abi-results/iot-checked-close.c -o abi-results/check-iot-checked-close
abi-results/check-iot-checked-close
python3 tools/iot/prepare-close-chain-check.py "$bundle" abi-results/iot-close-chain.c
host_gcc "-I$bundle/include" abi-results/iot-close-chain.c -o abi-results/check-iot-close-chain
abi-results/check-iot-close-chain
python3 tools/iot/prepare-mbss-last-close-check.py "$bundle" abi-results/iot-mbss-last-close.c
host_gcc "-I$bundle/include" abi-results/iot-mbss-last-close.c -o abi-results/check-iot-mbss-last-close
abi-results/check-iot-mbss-last-close
for variant in base hnat probe; do
  flags=()
  case "$variant" in
    hnat) flags+=(-DCONFIG_RA_HW_NAT_WIFI_NEW_ARCH) ;;
    probe) flags+=(-DIFUP_IN_PROBE) ;;
  esac
  host_gcc "${flags[@]}" \
    "-I$bundle/include" \
    "$bundle/check-main-close.c" \
    -o "abi-results/check-iot-main-close-$variant"
  "abi-results/check-iot-main-close-$variant" | tee "abi-results/iot-main-close-$variant.txt"
  host_gcc "${flags[@]}" -DCONFIG_AP_SUPPORT \
    "-I$bundle/include" \
    "$bundle/check-main-open.c" \
    -o "abi-results/check-iot-main-open-$variant"
  "abi-results/check-iot-main-open-$variant" | tee "abi-results/iot-main-open-$variant.txt"
done
python3 tools/iot/prepare-mbss-open-close-check.py "$bundle" abi-results/iot-mbss-open-close.c
for flags in '' '-DMT_MAC' '-DMT_MAC -DCONFIG_RA_HW_NAT_WIFI_NEW_ARCH'; do
  host_gcc $flags "-I$bundle/include" abi-results/iot-mbss-open-close.c -o abi-results/check-iot-mbss-open-close
  abi-results/check-iot-mbss-open-close
done
python3 tools/iot/prepare-mbss-admission-check.py \
  "$bundle" abi-results/iot-mbss-admission.c
for variant in base mt mt-hnat; do
  flags=()
  if [ "$variant" != base ]; then flags+=(-DMT_MAC); fi
  if [ "$variant" = mt-hnat ]; then flags+=(-DCONFIG_RA_HW_NAT_WIFI_NEW_ARCH); fi
  host_gcc "${flags[@]}" \
    "-I$bundle/include" \
    abi-results/iot-mbss-admission.c -o "abi-results/check-iot-mbss-admission-$variant"
  "abi-results/check-iot-mbss-admission-$variant" | tee "abi-results/iot-mbss-admission-$variant.txt"
done
python3 tools/iot/prepare-queued-composition-check.py \
  "$bundle" abi-results/iot-bundle-queue.c \
  --cleanup-candidate "$bundle"
host_gcc "-I$bundle/include" abi-results/iot-bundle-queue.c -o abi-results/check-iot-bundle-queue
abi-results/check-iot-bundle-queue | tee abi-results/iot-bundle-queue.txt
python3 tools/iot/prepare-beacon-guard-check.py \
  "$driver/ap/ap_connect.c" \
  abi-results/iot-beacon-guard-candidate.c abi-results/iot-beacon-guard-check.c
for mode in base wds; do
  flags=()
  if [ "$mode" = wds ]; then flags+=(-DWDS_SUPPORT); fi
  host_gcc "${flags[@]}" abi-results/iot-beacon-guard-check.c -o "abi-results/check-iot-beacon-$mode"
  "abi-results/check-iot-beacon-$mode" | tee "abi-results/iot-beacon-$mode.txt"
done
for mode in base mt hnat; do
  flags=()
  if [ "$mode" != base ]; then flags+=(-DMT_MAC); fi
  if [ "$mode" = hnat ]; then flags+=(-DCONFIG_RA_HW_NAT_WIFI_NEW_ARCH); fi
  host_gcc "${flags[@]}" abi-results/iot-mbss-open-check.c -o "abi-results/check-iot-mbss-$mode"
  "abi-results/check-iot-mbss-$mode" | tee "abi-results/iot-mbss-$mode.txt"
done

# Compile the same sources for the target.
compiler="$(find "$PWD/toolchain" -name mipsel-linux-uclibc-gcc -print -quit)"
test -n "$compiler"
for unit in control-mailbox control-server check-control-mailbox check-control-channel; do
  "$compiler" -std=gnu11 -Wall -Wextra -Werror -O2 -mips32r2 -mabi=32 -msoft-float -Itools/iot \
    -c "tools/iot/$unit.c" -o "abi-results/iot-$unit-mips.o"
done
mips_gcc -c abi-results/iot-mbss-init-check.c -o abi-results/iot-mbss-init-mips.o
mips_gcc -c abi-results/iot-mbss-close-check.c -o abi-results/iot-mbss-close-mips.o
mips_gcc -c abi-results/iot-mbss-cr-check.c -o abi-results/iot-mbss-cr-mips.o
for unit in mbss-init mbss-open-state mbss-close mbss-cr mbss-open mbss-abort-open netdev-create beacon-guard dma-idle beacon-recovery beacon-kickout bss-sync pdma-reset-gate; do
  extra=()
  if [ "$unit" = beacon-recovery ]; then extra=(-Wno-sign-compare); fi
  mips_gcc -Itools/iot \
    "${extra[@]}" \
    -c "abi-results/iot-radio-errors/$unit-check.c" -o "abi-results/iot-bundle-$unit-mips.o"
done
mips_gcc -c abi-results/iot-netdev-create-check.c -o abi-results/iot-netdev-create-mips.o
mips_gcc -c abi-results/iot-dma-idle-check.c -o abi-results/iot-dma-idle-mips.o
mips_gcc -Itools/iot \
  -c tools/iot/check-radio-result.c -o abi-results/iot-radio-result-mips.o
mips_gcc -Itools/iot \
  -c abi-results/iot-mcu-result-check.c -o abi-results/iot-mcu-result-mips.o
mips_gcc -c abi-results/iot-radio-builder-check.c -o abi-results/iot-radio-builder-mips.o
mips_gcc -c abi-results/iot-mcu-sender-check.c -o abi-results/iot-mcu-sender-mips.o
mips_gcc -c abi-results/iot-mcu-dispatch-check.c -o abi-results/iot-mcu-dispatch-mips.o
mips_gcc -c abi-results/iot-mcu-kickout-check.c -o abi-results/iot-mcu-kickout-mips.o
"$compiler" -std=c11 -Wall -Wextra -Werror -Wno-unused-but-set-variable -O2 -mips32r2 -mabi=32 -msoft-float \
  -c abi-results/iot-control-ring-check.c -o abi-results/iot-control-ring-mips.o
mips_gcc -c abi-results/iot-checked-enqueue.c -o abi-results/iot-checked-enqueue-mips.o
mips_gcc -Itools/iot \
  -c abi-results/iot-queued-composition.c -o abi-results/iot-queued-composition-mips.o
mips_gcc -Iabi-results/iot-queue-cleanup/include -c abi-results/iot-queued-slices.c -o abi-results/iot-queued-slices-mips.o
mips_gcc "-I$bundle/include" -c abi-results/iot-bundle-queue.c -o abi-results/iot-bundle-queue-mips.o
mips_gcc -Itools/iot \
  -c tools/iot/check-queued-result.c -o abi-results/iot-queued-result-mips.o
for mode in base wds; do
  flags=()
  if [ "$mode" = wds ]; then flags+=(-DWDS_SUPPORT); fi
  mips_gcc "${flags[@]}" -c abi-results/iot-beacon-guard-check.c -o "abi-results/iot-beacon-$mode-mips.o"
done
for unit in status dispatch dns-disable; do
  mips_gcc -c "abi-results/iot-$unit-core.c" -o "abi-results/iot-$unit-core-mips.o"
done
for mode in base mt hnat; do
  flags=()
  if [ "$mode" != base ]; then flags+=(-DMT_MAC); fi
  if [ "$mode" = hnat ]; then flags+=(-DCONFIG_RA_HW_NAT_WIFI_NEW_ARCH); fi
  mips_gcc "${flags[@]}" -c abi-results/iot-mbss-open-check.c -o "abi-results/iot-mbss-$mode-mips.o"
done
notify_header="$(find source/trunk -name notify_rc.h -print -quit)"
test -n "$notify_header"
"$compiler" -std=gnu11 -Wall -Wextra -Werror -O2 -mips32r2 -mabi=32 -msoft-float -Itools/iot \
  -I"$(dirname "$notify_header")" -c tools/iot/control-client.c -o abi-results/iot-control-client-mips.o
