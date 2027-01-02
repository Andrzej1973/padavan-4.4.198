#!/usr/bin/env python3
"""Regression tests for PR firmware platform selection."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/repository"))
from board_catalog import load

spec = spec_from_file_location("select_firmware_ci", ROOT / "tools/repository/select-firmware-ci.py")
if spec is None or spec.loader is None:
    raise SystemExit("Cannot load the firmware CI selector")
selector = module_from_spec(spec)
spec.loader.exec_module(selector)
select_affected = selector.select_affected

boards = load(ROOT)
enabled = {entry["id"] for entry in boards if entry.get("build_enabled")}
recipients = {entry["id"] for entry in boards
              if entry.get("build_enabled") and entry["recipe"] == "recipient"}

def selected(*paths):
    return set(select_affected(boards, paths))

assert len(enabled) == 18, f"Expected 18 enabled platforms, found {len(enabled)}"
assert selected("docs/BUILD-SYSTEM.md", "README.md") == set()
assert selected("tools/repository/audit.py") == set()
assert selected(".github/workflows/router-firmware-bundle.yml") == set()
assert selected(".internal/firmware/boards/profiles/mi-mini.config") == {"mi-mini"}
assert selected(".github/workflows/build-wr1200js-three-images.yml") == {"wr1200js"}
assert selected(".github/workflows/mt7621-recipient-firmware.yml") == recipients
assert selected(".internal/build-engine/compile/recipient.sh") == recipients
assert selected(".github/workflows/build-padavan-4.4-wr1200js.yml") == enabled
assert selected(".internal/firmware/boards/profiles/wr1200js.config") == enabled
assert selected(".internal/firmware/boards/boards.json") == enabled
assert selected("tools/ci/verify-wr1200js-firmware.sh") == enabled
assert selected("tools/prepare-miniupnpd.py") == enabled
assert selected("tools/abi-checks/control-mailbox.sh") == set()
assert selected("tools/abi-checks/control-mailbox.sh", "tools/prepare-miniupnpd.py") == enabled
# Recipient boards list "tools/**"; only the exact directory is excluded.
assert selected("tools/abi-checks-other/a.sh") == recipients
assert selected("tools/iot/control-mailbox.c") == enabled
assert set(select_affected(boards, [], all_boards=True)) == enabled

# The exclusion is safe only while no firmware build uses the directory.
ABI_CHECK_USERS = {
    ".github/workflows/band-steering-abi.yml",
    ".github/workflows/repository-navigation.yml",
    "tools/repository/select-firmware-ci.py",
    "tools/repository/check-firmware-ci.py",
}


def unexpected_users(names):
    return sorted(
        name for name in names
        if name not in ABI_CHECK_USERS and not name.endswith(".md")
        and not name.startswith("tools/abi-checks/")
    )


assert unexpected_users([*ABI_CHECK_USERS, "docs/BUILD-SYSTEM.md", "tools/abi-checks/a.sh"]) == []
assert unexpected_users(["tools/ci/build.sh"]) == ["tools/ci/build.sh"]
found = subprocess.run(
    ["git", "-C", str(ROOT), "grep", "-lzI", "abi-checks"], capture_output=True, text=True)
assert found.returncode == 0, "Cannot search for users of tools/abi-checks: " + found.stderr
users = unexpected_users(name for name in found.stdout.split("\0") if name)
assert not users, "tools/abi-checks is used outside the ABI checks: " + ", ".join(users)

print("PASS: firmware CI selector covers board-local, shared, documentation-only and full-build changes")
