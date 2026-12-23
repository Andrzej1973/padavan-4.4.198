#!/usr/bin/env python3
"""Verify MI-4 IoT source staging consumes shared Band Steering preparations once."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
r4 = (root / "tools/prepare-mi-4-iot-source.sh").read_text(encoding="utf-8")
shared = (root / "tools/band-steering/prepare-source-integration.py").read_text(encoding="utf-8")
workflow = (root / ".github/workflows/mi-4-standard-kernel.yml").read_text(encoding="utf-8")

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

print("PASS: MI-4 IoT staging reuses common NVRAM/RC preparations and its CI check runs after checkout")
