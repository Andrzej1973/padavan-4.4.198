#!/usr/bin/env python3
"""Regression tests for commit-pinned manual Builder configuration overrides."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".internal/build-engine/configuration"))
from manual_config import (  # noqa: E402
    board_entry,
    resolve_config,
    verify_override_propagation,
)

registry = json.loads((ROOT / ".internal/firmware/boards/boards.json").read_text(encoding="utf-8"))
validated_profiles = 0

# Every active recipient recipe must resolve both target-identity and donor-identity
# configs without mutating its canonical per-board profile file.
sys.path.insert(0, str(ROOT / ".internal/build-engine/prepare"))
import recipient_recipe  # noqa: E402
recipient_profiles = 0
for row in registry["boards"]:
    if row.get("recipe") != "recipient":
        continue
    target = recipient_recipe.board(row["product"])
    for profile in row.get("profiles", []):
        base = recipient_recipe.registry.profile_config(target, profile)
        before = base.read_bytes()
        requested, donor, report = recipient_recipe.resolve_profile_config(target, profile, None)
        assert f'CONFIG_FIRMWARE_PRODUCT_ID="{row["product"]}"' in requested.splitlines()
        assert 'CONFIG_FIRMWARE_PRODUCT_ID="WR1200JS"' in donor.splitlines()
        assert report["product"] == row["product"]
        assert recipient_recipe.registry.profile_config(target, profile).read_bytes() == before
        recipient_profiles += 1
assert recipient_profiles > 0

# Every currently admitted board/profile must continue to pass with no override.
for row in registry["boards"]:
    target = board_entry(ROOT, row["id"])
    for profile in row.get("profiles", []):
        base = ROOT / row.get("profile_configs", {}).get(profile, row["config"])
        original = base.read_bytes()
        resolved, report = resolve_config(ROOT, target, profile, base, None)
        assert report["status"] == "validated", (row["id"], profile)
        assert report["product"] == row["product"]
        assert report["requested_config_sha256"]
        assert (ROOT / report["base_config"]).read_bytes() == original
        validated_profiles += 1

# A normal manual toggle changes only the requested selector and never the source profile.
wr = board_entry(ROOT, "wr1200js")
wr_base = ROOT / wr["config"]
before = wr_base.read_bytes()
with tempfile.TemporaryDirectory(prefix="builder-manual-config-") as folder:
    custom = ROOT / ".internal/firmware/boards/custom/.manual-config-fixture.config"
    custom.write_text(
        "# Temporary regression fixture\nCONFIG_FIRMWARE_INCLUDE_IPERF3=n\n",
        encoding="utf-8",
    )
    try:
        resolved, report = resolve_config(ROOT, wr, "Standard", wr_base,
                                          ".internal/firmware/boards/custom/.manual-config-fixture.config")
        assert "CONFIG_FIRMWARE_INCLUDE_IPERF3=n\n" in resolved
        assert report["overrides"] == [{"selector": "CONFIG_FIRMWARE_INCLUDE_IPERF3", "value": "n"}]
        assert report["override_file"]["sha256"]
        requested = Path(folder) / "firmware-requested.config"
        effective = Path(folder) / "firmware-effective.config"
        requested.write_text(resolved, encoding="utf-8")
        effective.write_text(resolved, encoding="utf-8")
        report_path = Path(folder) / "firmware-config-validation.json"
        report_path.write_text(json.dumps(report), encoding="utf-8")
        propagation = verify_override_propagation(report_path, requested, effective, "WR1200JS")
        assert propagation["passed"]
    finally:
        custom.unlink(missing_ok=True)
assert wr_base.read_bytes() == before

def reject(name, content, board="wr1200js", profile="Standard"):
    path = ROOT / ".internal/firmware/boards/custom/.manual-config-fixture.config"
    path.write_text(content, encoding="utf-8")
    try:
        target = board_entry(ROOT, board)
        base = ROOT / target.get("profile_configs", {}).get(profile, target["config"])
        try:
            resolve_config(ROOT, target, profile, base,
                           ".internal/firmware/boards/custom/.manual-config-fixture.config")
        except ValueError as error:
            if name not in str(error):
                raise AssertionError(f"{name!r} not in diagnostic: {error}") from error
        else:
            raise AssertionError(f"Invalid override accepted: {name}")
    finally:
        path.unlink(missing_ok=True)

reject("duplicate override", "CONFIG_FIRMWARE_INCLUDE_IPERF3=n\nCONFIG_FIRMWARE_INCLUDE_IPERF3=y\n")
reject("unknown Builder selector", "CONFIG_FIRMWARE_INCLUDE_NOT_A_REAL_SERVICE=y\n")
reject("use one CONFIG_FIRMWARE", "CONFIG_FIRMWARE_INCLUDE_IPERF3=maybe\n")
reject("controlled by hardware/profile", "CONFIG_FIRMWARE_ENABLE_USB=n\n")
reject("controlled by hardware/profile", "CONFIG_FIRMWARE_INCLUDE_SQM=y\n")
reject("requires CONFIG_FIRMWARE_INCLUDE_WIREGUARD",
       "CONFIG_FIRMWARE_INCLUDE_WIREGUARD=n\nCONFIG_FIRMWARE_INCLUDE_AMNEZIAWG=y\n")
reject("no USB port", "CONFIG_FIRMWARE_INCLUDE_USBIP=y\n", board="mi-4c")
reject("board-excluded", "CONFIG_FIRMWARE_INCLUDE_WIREGUARD=y\n", board="archer-c20-v4")
reject("no verified manual Builder image gate yet", "CONFIG_FIRMWARE_INCLUDE_UDPXY=y\n")
reject("no verified manual Builder image gate yet", "CONFIG_FIRMWARE_ENABLE_SWAP=y\n")
reject("no verified manual Builder image gate yet", "CONFIG_FIRMWARE_INCLUDE_TCPDUMP=n\n")
reject("no verified manual Builder image gate yet", "CONFIG_FIRMWARE_INCLUDE_NTFS_3G=y\n")
reject("no verified manual Builder image gate yet", "CONFIG_FIRMWARE_INCLUDE_AUDIO=y\n")
reject("no verified manual Builder image gate yet", "CONFIG_FIRMWARE_ENABLE_IPV6=n\n")

# The path must be under the custom-config directory, relative and non-symlinked.
for invalid in ("../profiles/wr1200js.config", "/tmp/override.config",
                ".internal/firmware/boards/custom/../profiles/wr1200js.config"):
    try:
        resolve_config(ROOT, wr, "Standard", wr_base, invalid)
    except ValueError:
        pass
    else:
        raise AssertionError(f"Unsafe override path accepted: {invalid}")

print(f"PASS manual Builder config validation: {validated_profiles} maintained board/profile defaults and negative override fixtures")
