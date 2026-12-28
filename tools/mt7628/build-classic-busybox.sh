#!/usr/bin/env bash
# Build the SDK BusyBox and preserve its installed applet links.
set -euo pipefail

sdk=$(realpath "$1")
compiler=$(realpath "$2")
results=$(realpath "$3")
repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
source="$sdk/trunk/user/busybox/busybox-1.24.x"
romfs="$sdk/trunk/romfs-mi4c-busybox"

python3 "$repo/tools/prepare-target-busybox.py" "$sdk"
cp "$sdk/trunk/configs/boards/busybox.config" "$source/.config"
sed -i 's/^# CONFIG_MKTEMP is not set$/CONFIG_MKTEMP=y/' "$source/.config"
grep -qx CONFIG_MKTEMP=y "$source/.config"
make_args=(-C "$source" "CROSS_COMPILE=${compiler%gcc}" "CC=ccache $compiler")
make "${make_args[@]}" oldconfig </dev/null
make "${make_args[@]}" -j2
make "${make_args[@]}" "CONFIG_PREFIX=$romfs" install

for path in bin/sh bin/ash bin/mktemp bin/sed usr/bin/od usr/bin/readlink sbin/ifconfig sbin/insmod sbin/mdev sbin/udhcpc; do
    test "$romfs/$path" -ef "$romfs/bin/busybox"
done
test ! -e "$romfs/sbin/init"
install -D -m 0644 "$source/LICENSE" "$romfs/usr/share/licenses/busybox/LICENSE"
(
    cd "$romfs"
    find . \( -type f -o -type l \) -print0 | sort -z |
        tar --null --files-from=- -cf "$results/busybox-romfs.tar"
)
(cd "$results" && sha256sum busybox-romfs.tar >> SHA256SUMS)
