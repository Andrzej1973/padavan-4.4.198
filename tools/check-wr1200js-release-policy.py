#!/usr/bin/env python3
"""Verify that Standard WR1200JS defaults exclude experimental lanes."""

from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / ".github/workflows/build-multiple-boards.yml"
REUSABLE = ROOT / ".github/workflows/build-padavan-4.4-wr1200js.yml"


def input_default(text: str, name: str) -> str:
    match = re.search(
        rf"^      {re.escape(name)}:\n(?:        .*\n)*?        default: ([^\n]+)$",
        text,
        re.MULTILINE,
    )
    if not match:
        raise AssertionError(f"missing default for workflow input {name}")
    return match.group(1).strip()


def require_block_condition(text: str, step: str, condition: str) -> None:
    pattern = (
        rf"^      - name: {re.escape(step)}\n"
        rf"        if: \$\{{\{{ {re.escape(condition)} \}}\}}\n"
    )
    if not re.search(pattern, text, re.MULTILINE):
        raise AssertionError(f"{step} must use condition: {condition}")


parent = PARENT.read_text(encoding="utf-8")
reusable = REUSABLE.read_text(encoding="utf-8")

assert input_default(parent, "run_candidate_checks") == "false"
assert input_default(parent, "sqm_profile") == "excluded"
assert input_default(reusable, "run_candidate_checks") == "false"
assert input_default(reusable, "iot_package_only") == "false"
assert input_default(reusable, "sqm_profile") == "excluded"
assert "default: profile" not in parent
assert "default: profile" not in reusable

require_block_condition(
    reusable,
    "Check IoT host compiler compatibility early",
    "inputs.run_candidate_checks && !inputs.iot_package_only",
)
assert "hashFiles('tools/iot/check-host-compatibility.py')" not in reusable

prepared = (ROOT / ".internal/firmware/boards/profiles/wr1200js.config").read_text(encoding="utf-8")
assert "\nCONFIG_FIRMWARE_INCLUDE_SQM=n\n" in "\n" + prepared + "\n"

print(
    "PASS WR1200JS release policy: Standard defaults exclude SQM and "
    "experimental IoT host/candidate checks"
)
