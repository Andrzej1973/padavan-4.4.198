#!/usr/bin/env python3
"""Regression tests for commit-pinned manual Builder configuration overrides."""

from __future__ import annotations

import ast
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".internal/build-engine/configuration"))
from manual_config import (  # noqa: E402
    SUPPORTED_MANUAL_SELECTORS,
    board_entry,
    resolve_config,
    verify_override_propagation,
)

# Bind the user-facing allowlist to selectors that the final-image auditor
# actually maps to an exact service/runtime/web gate.
checker_path = ROOT / "tools/check-target-busybox.py"
checker_text = checker_path.read_text(encoding="utf-8")
checker_tree = ast.parse(checker_text)


def checker_assignment(name):
    matches = [
        node.value for node in checker_tree.body
        if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == name for target in node.targets)
    ]
    if len(matches) != 1:
        raise AssertionError(f"Expected one {name} assignment in {checker_path}")
    return ast.literal_eval(matches[0])


selector_classes = checker_assignment("selector_classes")
service_entrypoints = checker_assignment("service_entrypoints")
mapped_service_selectors = {
    selector for _group, selectors, _paths in service_entrypoints for selector in selectors
}
runtime_gates = {
    "qos": "qos_exact_romfs_gate",
    "zram": "zram_exact_romfs_busybox_gate",
    "sfe": "sfe_exact_romfs_gate",
}
web_gates = {"wpad": "wpad_exact_romfs_gate"}
for selector in SUPPORTED_MANUAL_SELECTORS:
    assert selector in selector_classes, f"{selector} is not classified by the image auditor"
    kind, group = selector_classes[selector]
    if kind == "service":
        assert selector in mapped_service_selectors, f"{selector} has no selected-service entrypoint map"
    elif kind == "runtime_feature":
        gate = runtime_gates.get(group)
        assert gate and gate in checker_text, f"{selector} has no dedicated runtime image gate"
    elif kind == "web_feature":
        gate = web_gates.get(group)
        assert gate and gate in checker_text, f"{selector} has no dedicated web image gate"
    else:
        raise AssertionError(f"{selector} is classified as {kind}, not a supported service/runtime/web selector")
print(f"PASS {len(SUPPORTED_MANUAL_SELECTORS)} manual selectors are bound to exact-image service/runtime/web gates")

# The WR three-profile bundle must package effective config and manual evidence
# for Standard, SQM and IoT from the common profile loop, not IoT alone.
tripack_path = ROOT / "tools/package-wr1200js-three-images.py"
tripack_source = tripack_path.read_text(encoding="utf-8")
tripack_tree = ast.parse(tripack_source)
profile_loop = next(
    node for node in ast.walk(tripack_tree)
    if isinstance(node, ast.For)
    and isinstance(node.target, ast.Tuple)
    and isinstance(node.target.elts[0], ast.Name)
    and node.target.elts[0].id == "profile"
    and isinstance(node.iter, ast.Call)
    and isinstance(node.iter.func, ast.Attribute)
    and node.iter.func.attr == "items"
)
common_manual_loops = [
    node for node in profile_loop.body
    if isinstance(node, ast.For)
    and isinstance(node.iter, ast.Call)
    and isinstance(node.iter.func, ast.Name)
    and node.iter.func.id == "verify_manual_config"
]
assert len(common_manual_loops) == 1, "Manual config evidence must be verified for every WR profile"
common_loop = common_manual_loops[0]
common_loop_text = ast.get_source_segment(tripack_source, common_loop) or ""
assert 'archive.write(evidence' in common_loop_text
assert 'checksums.append(' in common_loop_text
verify_helper = next(node for node in tripack_tree.body if isinstance(node, ast.FunctionDef)
                     and node.name == "verify_manual_config")
verify_helper_text = ast.get_source_segment(tripack_source, verify_helper) or ""
assert 'exactly_one(folder, "firmware-effective.config")' in verify_helper_text
assert 'effective_config_path' in verify_helper_text.split("return", 1)[1]
print("PASS WR Standard, SQM and IoT tripack includes effective config and manual evidence in SHA256SUMS")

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
        "# Temporary regression fixture\nCONFIG_FIRMWARE_INCLUDE_IPERF3=n\nCONFIG_FIRMWARE_INCLUDE_SSLOCAL=n\n",
        encoding="utf-8",
    )
    try:
        resolved, report = resolve_config(ROOT, wr, "Standard", wr_base,
                                          ".internal/firmware/boards/custom/.manual-config-fixture.config")
        assert "CONFIG_FIRMWARE_INCLUDE_IPERF3=n\n" in resolved
        assert "CONFIG_FIRMWARE_INCLUDE_SSLOCAL=n\n" in resolved
        assert report["overrides"] == [
            {"selector": "CONFIG_FIRMWARE_INCLUDE_IPERF3", "value": "n"},
            {"selector": "CONFIG_FIRMWARE_INCLUDE_SSLOCAL", "value": "n"},
        ]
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
reject("derived from CONFIG_FIRMWARE_INCLUDE_SSREDIR and CONFIG_FIRMWARE_INCLUDE_SSLOCAL",
       "CONFIG_FIRMWARE_INCLUDE_SHADOWSOCKS=n\n", board="rt-ac1200gu")
reject("requires CONFIG_FIRMWARE_INCLUDE_WIREGUARD",
       "CONFIG_FIRMWARE_INCLUDE_WIREGUARD=n\nCONFIG_FIRMWARE_INCLUDE_AMNEZIAWG=y\n")
reject("no USB port", "CONFIG_FIRMWARE_INCLUDE_USBIP=y\n", board="mi-4c")
reject("board-excluded", "CONFIG_FIRMWARE_INCLUDE_WIREGUARD=y\n", board="archer-c20-v4")
reject("no verified manual Builder image gate yet", "CONFIG_FIRMWARE_INCLUDE_UDPXY=y\n")
reject("no verified manual Builder image gate yet", "CONFIG_FIRMWARE_ENABLE_SWAP=y\n")
reject("no verified manual Builder image gate yet", "CONFIG_FIRMWARE_INCLUDE_TCPDUMP=n\n")
reject("no verified manual Builder image gate yet", "CONFIG_FIRMWARE_INCLUDE_NTFS_3G=y\n")
reject("no verified manual Builder image gate yet", "CONFIG_FIRMWARE_INCLUDE_FS_TOOLS=n\n")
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
