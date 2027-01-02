#!/usr/bin/env bash
# Run ci-check-control-mailbox.sh with stub tools. A failed compiler, host
# check or MIPS compilation must stop it with the original exit code.
set -euo pipefail
script=$(cd "$(dirname "$0")" && pwd)/ci-check-control-mailbox.sh
fixture=$(mktemp -d)
trap 'rm -r -- "$fixture"' EXIT
mkdir -p "$fixture"/{bin,toolchain,source/trunk/user/rc}
touch "$fixture/source/trunk/user/rc/notify_rc.h"
cat > "$fixture/stub" <<'STUB'
#!/usr/bin/env bash
case "${0##*/} $*" in
  *"$FAIL_ON"*) echo "stub failure: $FAIL_ON" >&2; exit 7 ;;
esac
echo "${0##*/}" >> "$CALLS"
while [ $# -gt 1 ]; do
  if [ "$1" = -o ]; then cp "$STUB" "$2"; fi
  shift
done
echo PASS
STUB
chmod +x "$fixture/stub"
for tool in bin/gcc bin/python3 bin/grep bin/cat toolchain/mipsel-linux-uclibc-gcc; do
  cp "$fixture/stub" "$fixture/$tool"
done

run() {
  rm -rf -- "$fixture/abi-results"
  mkdir "$fixture/abi-results"
  : > "$fixture/calls"
  status=0
  (cd "$fixture" && FAIL_ON=$1 STUB="$fixture/stub" CALLS="$fixture/calls" \
    PATH="$fixture/bin:$PATH" bash "$script") > "$fixture/output" 2>&1 || status=$?
}

run 'no such command'
test "$status" = 0
test -s "$fixture/abi-results/iot-control-mailbox.txt"
test -f "$fixture/abi-results/iot-control-client-mips.o"
grep -qx mipsel-linux-uclibc-gcc "$fixture/calls"

# The second case fails before "| tee"; pipefail must keep its status.
for failure in '-o abi-results/check-iot-control-mailbox' \
    'check-iot-mbss-cr ' 'prepare-netdev-create-check.py' \
    '-o abi-results/iot-control-client-mips.o'; do
  run "$failure"
  if [ "$status" != 7 ] || ! grep -Fq "stub failure: $failure" "$fixture/output"; then
    echo "Lost failure of '$failure': status $status" >&2
    exit 1
  fi
done
echo 'PASS: control mailbox checks keep command failures and diagnostics'
