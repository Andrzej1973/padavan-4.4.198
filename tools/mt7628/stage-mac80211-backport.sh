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
