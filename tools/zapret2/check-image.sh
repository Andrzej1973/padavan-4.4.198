#!/usr/bin/env bash
# check-image.sh ROMFS KERNEL_CONFIG   start the nfqws2 of a finished MIPS image with every built-in strategy
set -euo pipefail
romfs=$(realpath "$1") config=$2 data=/usr/share/zapret2
work=$(mktemp -d)
trap 'rm -r "$work"' EXIT
failed=0
fail() { echo "Zapret2: $*" >&2; failed=1; }
target() { timeout 60s qemu-mipsel-static -L "$romfs" "$@"; }

for option in NETFILTER_NETLINK_QUEUE NETFILTER_XT_TARGET_NFQUEUE IP_NF_MANGLE; do
  grep -Eq "^CONFIG_$option=[ym]$" "$config" || fail "the kernel lacks $option"
done
grep -qx CONFIG_NETFILTER_XT_SET=y "$config" || [ -n "$(find "$romfs/lib/modules" -name xt_set.ko -print -quit)" ] ||
  fail 'the kernel cannot select clients by an address set'
for query in '-j NFQUEUE:--queue-bypass' '-m set:--match-set'; do
  help=$(target "$romfs/bin/xtables-multi" iptables ${query%%:*} --help 2>&1) || true
  grep -Fq -- "${query#*:}" <<< "$help" || fail "iptables lacks ${query#*:}"
done

echo example.com > "$work/hosts"
# A whole TLS ClientHello and one whose second record is missing.
cat > "$work/tls.lua" <<'LUA'
local whole = tls_dissect(tls_google)
assert(whole and whole.handshake[1].dis, "ClientHello was not read")
local body = string.sub(tls_google, 6)
local first = "\22\3\1" .. bu16(100) .. string.sub(body, 1, 100)
local second = "\22\3\1" .. bu16(#body - 100) .. string.sub(body, 101)
local joined = tls_dissect(first .. second)
assert(joined and joined.handshake[1].data == body, "two records were not joined")
assert(tls_dissect(first) == nil, "half a ClientHello was accepted")
local part = tls_dissect(first, 1, true)
assert(part and #part.handshake[1].data == 100, "half a ClientHello was not kept")
print("TLS records read")
LUA
# The interpreter mode loads everything like the service but needs no root and no packet queue.
start() {
  target "$romfs/usr/sbin/nfqws2" --interpreter --qnum=200 "--lua-init=@$data/zapret-lib.lua" \
    "--lua-init=@$data/zapret-antidpi.lua" "--lua-init=@$data/zapret-auto.lua" "$@" < /dev/null > "$work/log" 2>&1
}
count=0
for preset in "$romfs$data"/presets/strategy*; do
  mapfile -t options < "$preset"
  if start "--hostlist=$work/hosts" "${options[@]}"; then
    count=$((count + 1))
  else
    fail "nfqws2 does not start with ${preset##*/}: $(tail -n 3 "$work/log")"
  fi
done
[ "$count" -gt 0 ] || fail 'no built-in strategy starts'
if ! start "--blob=tls_google:@$data/fake/tls_clienthello_www_google_com.bin" "--lua-init=@$work/tls.lua" ||
  ! grep -Fxq 'TLS records read' "$work/log"; then
  fail "the TLS functions do not work: $(tail -n 3 "$work/log")"
fi
if start --filter-tcp=443 --lua-desync=no_such_function; then fail 'nfqws2 accepts an unknown function'; fi
[ "$failed" = 0 ] || exit 1
echo "PASS nfqws2 of the image starts with its Lua library and $count built-in strategies"
