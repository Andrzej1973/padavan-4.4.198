#!/usr/bin/env bash
# Host tests of the MT7620 router programs: sockets, repeater uplink, printers, steering pair.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
port=.internal/firmware/overlay/padavan-4.4/candidates/mi-mini
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
for name in apcli-observe ethernet-plan printer-scan uplink; do
  gcc -std=gnu99 -Wall -Wextra -Werror "$port/check-mimini-$name.c" -o "$work/$name"
done
"$work/apcli-observe"
"$work/ethernet-plan"
"$work/printer-scan"
# The ICMP check opens a raw socket.
sudo "$work/uplink"
# BusyBox ash in the image has no "command" builtin.
if grep -n 'command -v' "$port/mimini-boot-status" "$port/mimini-switch-stage"; then
  echo 'Use "type" instead of "command -v" in router scripts' >&2
  exit 1
fi
python3 -B tools/mt7620/check-switch-stage.py
gcc -std=c11 -Wall -Wextra -Werror -O2 -fsanitize=address,undefined \
  tools/band-steering/{protocol,session,clients,aging,policy,grants,coordinator,check-mt76x2-pair}.c -o "$work/pair"
"$work/pair"
echo 'PASS MT7620 router programs on the host'
