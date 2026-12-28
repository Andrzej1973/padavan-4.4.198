#!/bin/bash
set -euo pipefail
kernel=$1
compiler=("$2")
if command -v ccache >/dev/null; then
    compiler=(ccache "${compiler[@]}")
fi
romfs=$3
sha=14fb5b4f15c2ea1d3e3912add38a4036088b93fa
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
archive="$work/openwrt.tar.gz"
curl -fsSL --retry 2 --max-time 60 "https://codeload.github.com/openwrt/openwrt/tar.gz/$sha" -o "$archive"
printf '%s  %s\n' 3afd97afff85caa7716493db4a6cccf9363c4f323a66e4182056ebe5d4278794 "$archive" | sha256sum --check
tar -xzf "$archive" -C "$work" --strip-components=1 \
        "openwrt-$sha/package/libs/libnl-tiny/src" \
        "openwrt-$sha/package/network/config/swconfig/src"
lib="$work/package/libs/libnl-tiny/src"
cli="$work/package/network/config/swconfig/src"
mkdir -p "$work/uapi/linux"
cp "$kernel/include/uapi/linux/switch.h" "$work/uapi/linux/"
python3 - "$cli/cli.c" <<'PY'
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
source = path.read_text().replace('#include <uci.h>\n', '').replace('\tCMD_LOAD,\n', '').replace('load <config>|', '')
for pattern in (r'static void\nswconfig_load_uci\(.*?\n}\n',
                r'\t\t} else if \(!strcmp\(arg, "load"\).*?(?=\t\t} else if)',
                r'\tcase CMD_LOAD:.*?(?=\tcase )'):
    source, count = re.subn(pattern, '', source, count=1, flags=re.S)
    if count != 1:
        raise SystemExit("Unexpected swconfig UCI source layout")
path.write_text(source)
PY
make -s -j1 -C "$lib" CC="${compiler[*]}" CFLAGS="-Os -fPIC"
(
    cd "$work"
    for source in cli swlib; do
        "${compiler[@]}" -D_GNU_SOURCE -include stdbool.h -include ctype.h -Os \
            -I"${cli#"$work"/}" -I"${lib#"$work"/}/include" -Iuapi \
            -c "${cli#"$work"/}/$source.c" -o "$source.o"
    done
    "${compiler[@]}" cli.o swlib.o -L"${lib#"$work"/}" -lnl-tiny -o swconfig
)
install -D -m 0755 "$work/swconfig" "$romfs/usr/sbin/swconfig"
install -D -m 0755 "$lib/libnl-tiny.so" "$romfs/lib/libnl-tiny.so"
