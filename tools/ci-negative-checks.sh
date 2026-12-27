# Source in CI steps that require a specific negative result.
require_exit_status() {
    local expected="$1" actual
    shift
    if "$@"; then
        actual=0
    else
        actual=$?
    fi
    if [ "$actual" -ne "$expected" ]; then
        printf 'Expected exit status %s, got %s: %s\n' "$expected" "$actual" "$*" >&2
        return 1
    fi
}

# For a workflow conditional, 1 means no match; any other error stops the step.
# Redirect output instead of using grep -q, which can hide read errors after a match.
ci_grep() {
    local status
    if grep "$@" >/dev/null; then
        return 0
    else
        status=$?
    fi
    if [ "$status" -ne 1 ]; then
        printf 'Cannot evaluate CI feature check (grep exit %s): %s\n' "$status" "$*" >&2
        exit "$status"
    fi
    return 1
}
