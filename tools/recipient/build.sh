#!/usr/bin/env bash
# Compatibility entry point for the recipient build engine.
set -euo pipefail

repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
exec bash "$repo/.internal/build-engine/compile/recipient.sh" "$@"
