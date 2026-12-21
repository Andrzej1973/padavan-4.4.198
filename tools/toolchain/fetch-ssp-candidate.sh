#!/usr/bin/env bash
# Fetch the reviewed MIPS SSP compiler and its pinned verification report.
set -euo pipefail

destination=${1:?output directory required}
base=https://github.com/Andrzej1973/padavan-4.4.198/releases/download/toolchain-source-ssp-v1
mkdir -p "$destination"
cd "$destination"

verify() {
sha256sum --check --strict <<'EOF'
06cfc5ba00ad0e6aaabb80713999c1b84ba360c366bc70ff33e4d3008711c323  result.json
96aef96e44acadb0e84a11acdbd164f4a5b2f3803310a70431642d31f2850b1f  mipsel-linux-uclibc-source-candidate.tar.xz
EOF
}

if verify >/dev/null 2>&1; then
  verify
  exit 0
fi

curl --fail --location --retry 3 --connect-timeout 20 --max-time 300 \
  --output result.json "$base/result.json"
curl --fail --location --retry 3 --connect-timeout 20 --max-time 600 \
  --output mipsel-linux-uclibc-source-candidate.tar.xz "$base/mipsel-linux-uclibc-source-candidate.tar.xz"
verify
