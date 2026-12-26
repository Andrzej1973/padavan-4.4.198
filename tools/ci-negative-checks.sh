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
