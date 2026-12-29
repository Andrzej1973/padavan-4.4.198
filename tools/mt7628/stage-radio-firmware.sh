#!/usr/bin/env bash
# Stage the original MT7628 MCU binaries and their redistribution notice.
set -euo pipefail

archive=$(realpath -- "${1:?Pinned mt76 source archive is required}")
output=${2:?New firmware staging directory is required}
revision=e326bc2ac4229220203c32e856dcb47d5ee5326d
expected=e01c53cb7ad6e25c78a062e320afebafedbeda5b3df85fdde64596b85d8d8696
actual=$(sha256sum < "$archive")
if [[ "${actual%% *}" != "$expected" ]]; then
    echo "Unexpected mt76 archive checksum for $revision" >&2
    exit 1
fi

scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
for file in mt7628_e1.bin mt7628_e2.bin LICENSE; do
    tar -xOf "$archive" "mt76-$revision/firmware/$file" > "$scratch/$file"
done
(
    cd -- "$scratch"
    sha256sum --check <<'SUMS'
5a98fa66fd772cd260cc9ac8d170feaa372c3b8ed43c1c2241e99c61b3b73636  mt7628_e1.bin
e654b1642e2bb22cd43a2423a5fb913fcb5c144fb9b903216c932e157f556b32  mt7628_e2.bin
77c0eb6b7915fdb17b328c1eff3d2074bff2025e88603ac59e01ffc07ba0b541  LICENSE
SUMS
)
mkdir -- "$output"
install -m 0644 "$scratch"/{mt7628_e1.bin,mt7628_e2.bin,LICENSE} "$output/"
