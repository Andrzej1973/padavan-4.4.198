#!/usr/bin/env python3
"""Verify the current pinned SSP toolchain policy, downloads and extraction."""
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
checks = (
    ("tools/check-toolchain-policy.py",),
    ("tools/toolchain/check-owned-candidate.py",),
    ("tools/toolchain/check-ssp-fetch.py",),
    ("tools/toolchain/check-extraction.py",),
    ("tools/toolchain/check-comparison.py",),
    ("tools/check-wr1200js-release-toolchain.py",),
    ("tools/check-mi-mini-release-toolchain.py",),
    ("tools/check-inadyn-prep.py",),
    ("tools/check-shared-service-versions.py",),
    ("tools/check-recipient-config-parity.py", "--board", "MI-4"),
    ("tools/check-recipient-config-parity.py", "--board", "RT-AC1200GU"),
    ("tools/check-recipient-config-parity.py", "--board", "SNR-ME1"),
    ("tools/check-recipient-config-parity.py", "--board", "MI-R3Gv2"),
    ("tools/repository/check-bundle-release-publish.py",),
)
for command in checks:
    subprocess.run([sys.executable, "-B", str(root / command[0]), *command[1:]], cwd=root, check=True)
print("PASS active firmware workflows use the owned SSP release, verify downloads and reject unsafe archives")
