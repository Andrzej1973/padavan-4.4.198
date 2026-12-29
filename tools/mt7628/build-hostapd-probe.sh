#!/usr/bin/env bash
# Cross-build a standalone nl80211 AP service for the Mi Router 4C.
set -euo pipefail

compiler=$(realpath -- "${1:?Pinned MIPS compiler is required}")
output=$(realpath -m -- "${2:?New output directory is required}")
mkdir -- "$output"
cd -- "$output"

curl -fsSL --retry 3 https://w1.fi/releases/hostapd-2.11.tar.gz -o hostapd.tar.gz
curl -fsSL --retry 3 https://github.com/thom311/libnl/releases/download/libnl3_11_0/libnl-3.11.0.tar.gz -o libnl.tar.gz
sha256sum --check <<'SUMS'
2b3facb632fd4f65e32f4bf82a76b4b72c501f995a4f62e330219fe7aed1747a  hostapd.tar.gz
2a56e1edefa3e68a7c00879496736fdbf62fc94ed3232c0baba127ecfa76874d  libnl.tar.gz
SUMS
tar -xf hostapd.tar.gz
tar -xf libnl.tar.gz

cc="$compiler"
if command -v ccache >/dev/null; then
    cc="ccache $compiler"
fi
prefix="$output/libnl-target"
(
    cd libnl-3.11.0
    CC="$cc" ./configure --host="$("$compiler" -dumpmachine)" --prefix="$prefix" \
        --disable-cli --disable-shared --enable-static
    make -j"${MI4C_JOBS:-2}"
    make install
)

cat > hostapd-2.11/hostapd/.config <<'CONFIG'
CONFIG_DRIVER_NL80211=y
CONFIG_LIBNL32=y
CONFIG_IEEE80211N=y
CONFIG_NO_RADIUS=y
CONFIG_TLS=internal
CONFIG_CRYPTO=internal
CONFIG_INTERNAL_LIBTOMMATH=y
CONFIG
(
    unset PKG_CONFIG_PATH
    export PKG_CONFIG_LIBDIR="$prefix/lib/pkgconfig"
    libnl_flags=$(pkg-config --libs-only-L libnl-3.0 libnl-genl-3.0)
    test -n "$libnl_flags"
    LDFLAGS="$libnl_flags" make -C hostapd-2.11/hostapd -j"${MI4C_JOBS:-2}" \
        CC="$cc" hostapd hostapd_cli
)

mkdir -- artifacts
strip_tool=$("$compiler" -print-prog-name=strip)
for binary in hostapd hostapd_cli; do
    install -m 0755 "hostapd-2.11/hostapd/$binary" "artifacts/$binary"
    "$strip_tool" --strip-unneeded "artifacts/$binary"
    LC_ALL=C readelf -h "artifacts/$binary" > "artifacts/$binary.elf.txt"
    grep -Eq 'Class:[[:space:]]+ELF32' "artifacts/$binary.elf.txt"
    grep -Eq 'Data:.*little endian' "artifacts/$binary.elf.txt"
    grep -Eq 'Machine:.*MIPS' "artifacts/$binary.elf.txt"
    LC_ALL=C readelf -d "artifacts/$binary" > "artifacts/$binary.dynamic.txt"
    if grep -Eq '\(NEEDED\).*\[libnl[^]]*\]' "artifacts/$binary.dynamic.txt"; then
        echo "$binary unexpectedly requires a shared libnl library" >&2
        exit 1
    fi
done
install -m 0644 hostapd-2.11/COPYING artifacts/LICENSE.hostapd
install -m 0644 libnl-3.11.0/COPYING artifacts/LICENSE.libnl
(cd artifacts && sha256sum hostapd hostapd_cli LICENSE.* > SHA256SUMS)
