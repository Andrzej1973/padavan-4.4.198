#!/usr/bin/env bash
# Cross-compile the Classic AP call sites and their SDK link dependencies.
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
#define BOARD_VENDOR_URL "https://www.mi.com/"
#define BOARD_MODEL_URL "https://www.mi.com/global/product/mi-router-4c/"
#define BOARD_HAS_EPHY_1000 0
#define BOARD_NUM_ETH_EPHY 3
#define BOARD_HAS_5G_11AC 0
#define BOARD_NUM_ANT_2G_TX 2
#define BOARD_NUM_ANT_2G_RX 2
#define BOARD_NUM_ANT_5G_TX 0
#define BOARD_NUM_ANT_5G_RX 0
BOARD

cross=${compiler%gcc}
cc="ccache $compiler"
rc_dir="$trunk/user/rc"
sdk_flags=(
    ROOTDIR="$trunk" LINUXDIR=linux-4.4.x CC="$cc"
    CONFIG_BOARD_RAM_SIZE=64 CONFIG_FIRST_IF_NONE=y
    BOARD_HAS_2G_RADIO=1 BOARD_2G_IN_SOC=1
)
{
    make -C "$trunk/user/wireless_tools" CC="$cc" BUILD_STATIC=y \
        AR="${cross}ar" RANLIB="${cross}ranlib" libiw.a
    CFLAGS=-DUSE_SINGLE_MAC make -C "$shared" "${sdk_flags[@]}" LD="$cc" libshared.so
    CFLAGS="-DUSE_SINGLE_MAC -DRSTATS_SKIP_ESW -Werror=implicit-function-declaration -I$trunk/linux-4.4.x/drivers/net/ethernet/raeth" make -C "$rc_dir" "${sdk_flags[@]}" STRIP="${cross}strip" all
} 2>&1 | tee "$results/build.log"

cp "$rc_dir/rc" "$shared/libshared.so" "$trunk/user/wireless_tools/libiw.a" "$results/"
for binary in rc libshared.so libiw.a; do
    "${cross}readelf" -h -l -d "$results/$binary" > "$results/$binary.linked.elf.txt"
    grep -Eq 'Machine:.*MIPS' "$results/$binary.linked.elf.txt"
done
"${cross}nm" --defined-only "$results/libiw.a" > "$results/libiw.symbols.txt"
grep -Eq '[[:space:]]T[[:space:]]iw_get_basic_config$' "$results/libiw.symbols.txt"
for object in rc net_wifi detect_link net_wan net_lan rstats; do
    path="$trunk/user/rc/$object.o"
    "${cross}readelf" -h "$path" > "$results/$object.elf.txt"
    grep -Eq 'Machine:.*MIPS' "$results/$object.elf.txt"
    "${cross}nm" "$path" > "$results/$object.symbols.txt"
    cp "$path" "$results/"
done
grep -Eq '[[:space:]]U[[:space:]]restart_wifi_rt$' "$results/rc.symbols.txt"
grep -Eq '[[:space:]]T[[:space:]]restart_wifi_rt$' "$results/net_wifi.symbols.txt"
"${cross}strings" "$results/rc.o" | grep -Fx '/sbin/configure-mi-4c-switch'
"${cross}strings" "$results/net_wifi.o" | grep -Fx '/sbin/apply-mi-4c-ap.sh'
"${cross}strings" "$results/detect_link.o" | grep -Fx -- '--link-exit'
grep -Eq '[[:space:]]T[[:space:]]mi4c_port_link$' "$results/detect_link.symbols.txt"
grep -Eq '[[:space:]]U[[:space:]]mi4c_port_link$' "$results/net_wan.symbols.txt"
grep -Eq '[[:space:]]T[[:space:]]get_wan_ether_link_direct$' "$results/net_wan.symbols.txt"
if grep -Eq '[[:space:]]U[[:space:]]phy_status_port_bytes$' "$results/rstats.symbols.txt"; then
    echo "Mi Router 4C rstats still requires legacy switch counters" >&2
    exit 1
fi
"${cross}strings" "$results/libshared.so" | grep -Fx eth0.2
# List unresolved switch calls across the full SDK rc object list.
"${cross}nm" "$rc_dir/"*.o > "$results/rc-all.symbols.txt"
awk '$2 ~ /^phy_/ { if ($1 == "U") needed[$2] = 1 } $3 ~ /^phy_/ && $2 == "T" { defined[$3] = 1 } END { for (name in needed) if (!(name in defined)) print name }' \
    "$results/rc-all.symbols.txt" |
    sort -u > "$results/switch-link-dependencies.txt"
grep -Fq '[libshared.so]' "$results/rc.linked.elf.txt"
test ! -s "$results/switch-link-dependencies.txt"
(cd "$results" && sha256sum rc libshared.so libiw.a rc.o net_wifi.o detect_link.o net_wan.o net_lan.o rstats.o > SHA256SUMS)
applets="$trunk/romfs-mi4c-rc"
mkdir -p "$applets/sbin"
ROMFSDIR="$applets" make -C "$rc_dir" "${sdk_flags[@]}" \
    INSTALLDIR="$applets" ROMFSINST="$trunk/tools/romfs-inst.sh" romfs
cmp "$results/rc" "$applets/sbin/rc"
test "$(readlink "$applets/init")" = sbin/rc
for applet in init detect_link restart_firewall rstats radio2_restart; do
    test "$(readlink "$applets/sbin/$applet")" = rc
done
for applet in radio5_restart mtk_esw mdev_tty; do
    test ! -e "$applets/sbin/$applet"
done
(
    cd "$applets"
    find . -type l -print0 | sort -z |
        tar --null --files-from=- -cf "$results/rc-applets.tar"
)
toolchain=$(dirname "$(dirname "$compiler")")
sysroot=$("$compiler" -print-sysroot)
licenses="$toolchain/share/licenses/uClibc-ng"
install -D -m 0755 "$sysroot/lib/ld-uClibc.so.0" "$results/runtime/lib/ld-uClibc.so.0"
install -m 0755 "$sysroot/lib/libc.so.0" "$results/runtime/lib/libc.so.0"
install -D -m 0644 "$licenses/COPYING.LIB" "$results/runtime/usr/share/licenses/uClibc-ng/COPYING.LIB"
install -m 0644 "$licenses/ldso/COPYRIGHT" "$results/runtime/usr/share/licenses/uClibc-ng/ldso.COPYRIGHT"
(
    cd "$results"
    sha256sum rc-applets.tar >> SHA256SUMS
    find runtime -type f -print0 | sort -z | xargs -0 sha256sum >> SHA256SUMS
)
