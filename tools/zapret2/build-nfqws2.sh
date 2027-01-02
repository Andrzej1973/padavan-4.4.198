#!/bin/sh
# Build nfqws2 for the Padavan MIPS target with the pinned dependency sources.
# Usage: build-nfqws2.sh <padavan-tree> <output-binary>
# Requires CC, CFLAGS and LDFLAGS from the cross build environment.
set -eu

TREE=${1:?padavan tree}
OUT=${2:?output binary}
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
DEPS=${3:-$HERE/../../.internal/firmware/third_party/netfilter}
SRC="$TREE/trunk/user/zapret2/nfq2"

[ -d "$SRC" ] || { echo "missing nfq2 sources at $SRC" >&2; exit 2; }
[ -n "${CC:-}" ] || { echo "CC is not set" >&2; exit 2; }

BUILD=$(mktemp -d)
trap 'rm -rf "$BUILD"' EXIT

for pkg in libmnl-1.0.5 libnfnetlink-1.0.2 libnetfilter_queue-1.0.5; do
    tar -xjf "$DEPS/$pkg.tar.bz2" -C "$BUILD"
done

# These headers normally come from autotools. Only HAVE_VISIBILITY_HIDDEN is
# consulted, so an empty file is a valid build configuration for static use.
for pkg in libmnl-1.0.5 libnetfilter_queue-1.0.5; do
    : > "$BUILD/$pkg/src/config.h"
done

ZLIB_TAR=$(find "$TREE/trunk/libs/libz" -name 'zlib-*.tar.gz' -print -quit 2>/dev/null || true)
[ -n "$ZLIB_TAR" ] || { echo "zlib source archive not found in the Padavan tree" >&2; exit 2; }
tar -xzf "$ZLIB_TAR" -C "$BUILD"
ZLIB_DIR=$(dirname "$(find "$BUILD" -maxdepth 2 -name zlib.h -print -quit)")
[ -n "$ZLIB_DIR" ] || { echo "zlib.h missing after extraction" >&2; exit 2; }

mkdir -p "$BUILD/compat/sys"
printf '#include <stdint.h>\n#include <sys/types.h>\n#include <linux/capability.h>\n' \
    > "$BUILD/compat/sys/capability.h"

INC="-I$BUILD/compat -I$ZLIB_DIR -I$BUILD/libmnl-1.0.5/include -I$BUILD/libnfnetlink-1.0.2/include -I$BUILD/libnetfilter_queue-1.0.5/include"
mkdir -p "$BUILD/obj"

header_trace=
if [ -f .audit-headers ]; then
    header_trace="$PWD/nfqws2-headers.log"
    : > "$header_trace"
fi

target_cc() {
    # CC may contain a compiler-cache wrapper and its arguments.
    # shellcheck disable=SC2086
    if [ -z "$header_trace" ]; then
        $CC "$@"
        return
    fi
    printf '\nCompiler directory: %s\n' "$PWD" >> "$header_trace"
    printf 'Argument: %s\n' "$@" >> "$header_trace"
    # shellcheck disable=SC2086
    if $CC -H "$@" 2>"$BUILD/compiler-stderr"; then
        cat "$BUILD/compiler-stderr" >> "$header_trace"
        sed '/^\.\{1,\} /d' "$BUILD/compiler-stderr" >&2
    else
        status=$?
        cat "$BUILD/compiler-stderr" >> "$header_trace"
        cat "$BUILD/compiler-stderr" >&2
        return "$status"
    fi
}

compile_pkg() {
    prefix=$1
    dir=$2
    for f in "$dir"/*.c; do
        obj="$BUILD/obj/${prefix}_$(basename "$f" .c).o"
        # shellcheck disable=SC2086
        # Some dependencies embed __FILE__ in diagnostics.
        (cd "$dir" && target_cc ${CFLAGS:-} -Os -fno-strict-aliasing $INC -c "${f##*/}" -o "$obj")
    done
}

compile_pkg mnl "$BUILD/libmnl-1.0.5/src"
compile_pkg nfnl "$BUILD/libnfnetlink-1.0.2/src"
compile_pkg nfq "$BUILD/libnetfilter_queue-1.0.5/src"

for f in "$ZLIB_DIR"/*.c; do
    obj="$BUILD/obj/zlib_$(basename "$f" .c).o"
    # shellcheck disable=SC2086
    target_cc ${CFLAGS:-} -Os $INC -c "$f" -o "$obj"
done

# Lua 5.1 ships as sources in the pinned tree; embed it so the package does not
# depend on the lua51 package having been built first.
LUA_DIR="$TREE/trunk/user/lua51/lua-5.1.5/src"
[ -f "$LUA_DIR/lua.h" ] || { echo "lua.h not found at $LUA_DIR" >&2; exit 2; }
LUA_SRC=$(ls "$LUA_DIR"/*.c | grep -v -E '/(lua|luac)\.c$')

# shellcheck disable=SC2086
target_cc ${CFLAGS:-} -std=gnu99 -Os $INC -I"$LUA_DIR" \
    -o "$OUT" "$SRC"/*.c "$SRC"/crypto/*.c $LUA_SRC "$BUILD"/obj/*.o \
    -lm ${LDFLAGS:-}

echo "PASS built $OUT"
