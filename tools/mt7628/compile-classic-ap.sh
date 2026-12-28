#!/usr/bin/env bash
# Compile the staged Classic AP call sites with the SDK rc build rules.
set -euo pipefail

trunk="$(realpath "$1")/trunk"
compiler=$(realpath "$2")
results=$(realpath -m "$3")
mkdir -p "$results"

shared="$trunk/user/shared"
# Development-only board identity for the rc object build.
printf '%s\n' '# Xiaomi Mi Router 4C has no USB host ports.' > "$shared/board.mk"
cat > "$shared/ralink_board.h" <<'BOARD'
#define BOARD_PID "MI-4C"
#define BOARD_NAME "MI-4C"
#define BOARD_DESC "Xiaomi Mi Router 4C"
#define BOARD_VENDOR_NAME "Xiaomi"
#define BOARD_HAS_EPHY_1000 0
#define BOARD_HAS_5G_11AC 0
#define BOARD_NUM_ANT_2G_TX 2
#define BOARD_NUM_ANT_2G_RX 2
BOARD

cc="ccache $compiler"
CFLAGS=-Werror=implicit-function-declaration make -C "$trunk/user/rc" -j2 rc.o net_wifi.o ROOTDIR="$trunk" \
    LINUXDIR=linux-4.4.x CC="$cc" CONFIG_BOARD_RAM_SIZE=64 \
    CONFIG_FIRST_IF_NONE=y BOARD_HAS_2G_RADIO=1 BOARD_2G_IN_SOC=1 \
    2>&1 | tee "$results/build.log"

cross=${compiler%gcc}
for object in rc net_wifi; do
    path="$trunk/user/rc/$object.o"
    "${cross}readelf" -h "$path" > "$results/$object.elf.txt"
    grep -Eq 'Machine:.*MIPS' "$results/$object.elf.txt"
    "${cross}nm" "$path" > "$results/$object.symbols.txt"
    cp "$path" "$results/"
done
grep -Eq '[[:space:]]U[[:space:]]restart_wifi_rt$' "$results/rc.symbols.txt"
grep -Eq '[[:space:]]T[[:space:]]restart_wifi_rt$' "$results/net_wifi.symbols.txt"
"${cross}strings" "$results/net_wifi.o" | grep -Fx '/sbin/apply-mi-4c-ap.sh'
(cd "$results" && sha256sum rc.o net_wifi.o > SHA256SUMS)
