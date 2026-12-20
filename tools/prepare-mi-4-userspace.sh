#!/usr/bin/env bash
# Preserve the existing R4 entry point.
set -euo pipefail

exec bash "$(dirname -- "${BASH_SOURCE[0]}")/prepare-classic-userspace.sh" "$@" MI-4
