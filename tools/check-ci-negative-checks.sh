#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/ci-negative-checks.sh"

fixture="$(mktemp -d)"
trap 'rm -r -- "$fixture"' EXIT
printf 'CONFIG_ALLOWED=y\n' > "$fixture/config"
printf 'CONFIG_FORBIDDEN=y\n' > "$fixture/forbidden"

require_exit_status 1 grep -E '^CONFIG_FORBIDDEN=(y|m)$' "$fixture/config"
require_exit_status 1 cmp -s "$fixture/config" "$fixture/forbidden"

for file in "$fixture/forbidden" "$fixture/missing"; do
    if require_exit_status 1 grep -E '^CONFIG_FORBIDDEN=(y|m)$' "$file"; then
        echo "Negative grep check accepted $file" >&2
        exit 1
    fi
done
for file in "$fixture/config" "$fixture/missing"; do
    if require_exit_status 1 cmp -s "$fixture/config" "$file"; then
        echo "Negative cmp check accepted $file" >&2
        exit 1
    fi
done
if ! ci_grep '^CONFIG_ALLOWED=y$' "$fixture/config"; then
    exit 1
fi
if ci_grep '^CONFIG_FORBIDDEN=y$' "$fixture/config"; then
    exit 1
fi
require_exit_status 2 bash -c '
    source "$1"
    if ! ci_grep "^CONFIG_ALLOWED=y$" "$2"; then
        exit 0
    fi
' bash "$(dirname "$0")/ci-negative-checks.sh" "$fixture/missing"
require_exit_status 2 bash -c '
    source "$1"
    if ci_grep "^CONFIG_ALLOWED=y$" "$2" "$3"; then
        exit 0
    fi
    exit 1
' bash "$(dirname "$0")/ci-negative-checks.sh" "$fixture/config" "$fixture/missing"
echo 'PASS: negative CI checks distinguish absence, presence, and command errors'
