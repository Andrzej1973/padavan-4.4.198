#!/usr/bin/env bash
# Install the verified SSP compiler into the prepared WR1200JS SDK tree.
set -euo pipefail

revision=${1:?Expected SSP loader revision is required}
python3 tools/toolchain/install-candidate.py ssp-toolchain padavan-4.4/toolchain/toolchain-mipsel \
  --ssp-revision "$revision"
printf '%s\n' "$revision" > toolchain-loader-revision.txt
