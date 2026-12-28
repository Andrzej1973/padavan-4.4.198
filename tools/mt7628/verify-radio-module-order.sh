#!/usr/bin/env bash
# Emit ROMFS-relative module paths only after verifying the entire load order.
set -euo pipefail

romfs=${1:?ROMFS staging directory required}
release=${2:?Kernel release required}
backport=${3:?Backport mode required}
module_dir="lib/modules/$release/extra"

case "$backport" in
    true) modules=(compat cfg80211 mac80211 mt76 mt7603e) ;;
    false) modules=(mt76 mt7603e) ;;
    *) echo "Invalid radio backport mode: $backport" >&2; exit 1 ;;
esac

declare -A loaded=()
paths=()
for name in "${modules[@]}"; do
    path="$module_dir/$name.ko"
    [[ -f "$romfs/$path" ]]
    vermagic=$(modinfo -F vermagic "$romfs/$path")
    if [[ "${vermagic%% *}" != "$release" ]]; then
        echo "$name does not match kernel $release" >&2
        exit 1
    fi
    dependencies=$(modinfo -F depends "$romfs/$path")
    IFS=, read -r -a required <<< "$dependencies"
    for dependency in "${required[@]}"; do
        if [[ "${loaded[$dependency]:-}" != yes ]]; then
            echo "$name requires $dependency before it can load" >&2
            exit 1
        fi
    done
    loaded[$name]=yes
    paths+=("$path")
done

printf '%s\n' "${paths[@]}"
