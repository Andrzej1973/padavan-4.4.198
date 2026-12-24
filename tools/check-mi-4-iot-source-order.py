#!/usr/bin/env python3
"""Verify MI-4 IoT source staging consumes shared Band Steering preparations once."""
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
r4 = (root / "tools/prepare-mi-4-iot-source.sh").read_text(encoding="utf-8")
shared = (root / "tools/band-steering/prepare-source-integration.py").read_text(encoding="utf-8")
workflow = (root / ".github/workflows/mi-4-standard-kernel.yml").read_text(encoding="utf-8")
candidate_runner = (root / "tools/iot/ci-compile-merged-candidate.sh").read_text(encoding="utf-8")

shared_preparers = (
    "prepare-nvram-snapshot.py",
    "prepare-nvram-commit-order.py",
    "prepare-nvram-flash-readback.py",
    "prepare-profile-integration.py",
    "prepare-child-reaper.py",
    "prepare-wifi-lifecycle.py",
    "prepare-profile-snapshot.py",
)
for script in shared_preparers:
    if script not in shared:
        raise SystemExit("Common Band Steering integration does not own " + script)
    if script in r4:
        raise SystemExit("MI-4 IoT staging reruns shared one-shot preparation " + script)

if "band-steering-source-integration.json" not in r4:
    raise SystemExit("MI-4 IoT staging does not require the completed shared integration receipt")
if "configuration_snapshot_verified" not in r4 or "configuration_flash_readback_verified" not in r4:
    raise SystemExit("MI-4 IoT staging does not validate both native NVRAM capabilities")
if workflow.index("- uses: actions/checkout@v6") > workflow.index("python3 tools/check-mi-4-iot-source-order.py"):
    raise SystemExit("MI-4 IoT preparation-order check runs before checkout")
if candidate_runner.count('receipt="$sdk/band-steering-source-integration.json"') != 1:
    raise SystemExit("R4 driver probe must consume the shared Band Steering source receipt")
r4_marker = 'if [ "${IOT_R4_DRIVER_ONLY:-false}" = true ]; then'
r4_positions = [index for index in range(len(candidate_runner)) if candidate_runner.startswith(r4_marker, index)]
if len(r4_positions) < 3:
    raise SystemExit("R4 driver-only candidate branch is missing")
r4_branch = candidate_runner[r4_positions[1]:r4_positions[2]]
if (re.search(r"^\s*python3\s+.*prepare-(idle-aging|grant-readback|wps-guards|channel-stats|main-bss|off-ack|uninitialized-off)\.py", r4_branch, re.M)
        or 'cp "$receipt" "$root/"' not in r4_branch):
    raise SystemExit("R4 driver probe must reuse common preparation instead of reapplying one-shot patches")

print("PASS: MI-4 IoT staging and radio probe reuse common NVRAM/RC preparations exactly once")
