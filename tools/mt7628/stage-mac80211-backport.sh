#!/usr/bin/env bash
# Extract the wireless stack paired with the pinned LEDE mt76 driver.
set -euo pipefail

archive=$(realpath -- "${1:?Pinned compat-wireless archive is required}")
output=${2:?New backport staging directory is required}
expected=75e6d39e34cf156212a2509172a4a62b673b69eb4a1d9aaa565f7fa719fa2317
actual=$(sha256sum < "$archive")
if [[ "${actual%% *}" != "$expected" ]]; then
    echo "Unexpected compat-wireless-2017-01-31 archive checksum" >&2
    exit 1
fi

mkdir -- "$output"
tar -xf "$archive" --strip-components=1 -C "$output"
test -f "$output/include/net/mac80211.h"
test -f "$output/include/net/cfg80211.h"

# Late Linux 4.4 already exports the LED setter and uses flag-based GUP.
# This wireless-only configuration does not use the frame-vector shim.
sed -i 's/KERNEL_VERSION(4,6,0)/KERNEL_VERSION(4,4,302)/g' "$output/backport-include/linux/mm.h"
sed -i 's/KERNEL_VERSION(4,5,0)/KERNEL_VERSION(4,4,302)/' "$output/backport-include/linux/leds.h"
sed -i 's/^#if LINUX_VERSION_CODE >= KERNEL_VERSION(3,19,0)$/#if LINUX_VERSION_CODE >= KERNEL_VERSION(3,19,0) \&\& LINUX_VERSION_CODE < KERNEL_VERSION(4,4,302)/' "$output/compat/backport-4.5.c"
# The SDK defines current_user_ns as an inline function without USER_NS.
sed -i 's/^#ifndef current_user_ns$/#if LINUX_VERSION_CODE < KERNEL_VERSION(4,4,302) \&\& !defined(current_user_ns)/' "$output/backport-include/linux/cred.h"
