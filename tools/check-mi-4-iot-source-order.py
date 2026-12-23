#!/usr/bin/env python3
"""Verify MI-4 IoT source staging consumes shared Band Steering preparations once."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
r4 = (root / "tools/prepare-mi-4-iot-source.sh").read_text(encoding="utf-8")
shared = (root / "tools/band-steering/prepare-source-integration.py").read_text(encoding="utf-8")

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

print("PASS: MI-4 IoT staging requires the shared preparation receipt and does not reapply one-shot NVRAM/RC preparers")
