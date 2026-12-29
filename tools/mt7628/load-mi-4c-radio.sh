#!/bin/sh
# Install as /sbin/load-mi-4c-radio in the MT7628 development ROMFS.
set -eu

release=$(uname -r)
module_dir="lib/modules/$release/extra"
manifest=/etc/mi-4c/modules.load

if [ ! -s "$manifest" ] || [ ! -r /proc/modules ]; then
    echo "Mi Router 4C radio module list or /proc/modules is unavailable" >&2
    exit 1
fi

while IFS= read -r path; do
    case "$path" in
        "$module_dir/"compat.ko|"$module_dir/"cfg80211.ko|"$module_dir/"mac80211.ko|"$module_dir/"mt76.ko|"$module_dir/"mt7603e.ko)
            ;;
        *)
            echo "Invalid radio module path for kernel $release: $path" >&2
            exit 1
            ;;
    esac
    if [ ! -r "/$path" ]; then
        echo "Missing radio module: $path" >&2
        exit 1
    fi
done < "$manifest"

while IFS= read -r path; do
    name=${path##*/}
    name=${name%.ko}
    if ! grep -q "^$name " /proc/modules; then
        if ! insmod "/$path"; then
            echo "Failed to load radio module: $name" >&2
            exit 1
        fi
    fi
done < "$manifest"
