#!/usr/bin/env python3
"""Check Builder board records against the public schema and recipe paths."""
from collections import Counter
import copy
import json
import re
import runpy
import shutil
from pathlib import Path
import sys
import tempfile

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".internal/firmware/boards"))
from board_catalog import catalog, describe


def check_wr1200js(record):
    overlay = ROOT / ".internal/firmware/overlay/padavan-4.4/trunk"
    dts_dir = overlay / "linux-4.4.x/arch/mips/boot/dts/ralink"
    dts = (dts_dir / f"{record['dts']}.dts").read_text()
    layout = (dts_dir / "mt7621-spi-16m-wr1200js-layout.dtsi").read_text()
    board = (ROOT / record["hardware_evidence"] / "board.mk").read_text()
    if "mediatek,mt7621-soc" not in dts or record["soc"] != "MT7621":
        raise SystemExit("WR1200JS SoC differs from the active DTS")
    if '#include "mt7621-spi-16m-wr1200js-layout.dtsi"' not in dts:
        raise SystemExit("WR1200JS no longer uses the expected flash layout")
    for label, field in (("firmware", "firmware_limit_bytes"), ("ALL", "capacity_bytes")):
        size = re.search(rf'label = "{label}"; reg = <0x[0-9a-f]+ (0x[0-9a-f]+)>', layout)
        if not size or int(size[1], 16) != record["flash"][field]:
            raise SystemExit(f"WR1200JS {field} differs from the active DTS layout")
    if f"BOARD_NUM_USB_PORTS={record['usb_ports']}\n" not in board:
        raise SystemExit("WR1200JS USB count differs from board.mk")


def check_readme_catalog_update_preserves_wrapper(entries, development_boards):
    with tempfile.TemporaryDirectory() as directory:
        temporary_root = Path(directory)
        for name in ("README.md", "builder/README.md"):
            target = temporary_root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, target)

        readme = temporary_root / "README.md"
        before = readme.read_text(encoding="utf-8")
        start = "<!-- BEGIN GENERATED BOARD CATALOG -->"
        end = "<!-- END GENERATED BOARD CATALOG -->"
        if before.count(start) != 1 or before.count(end) != 1:
            raise SystemExit("README has invalid generated catalog markers")
        prefix, remainder = before.split(start, 1)
        _, suffix = remainder.split(end, 1)
        if "<details>" not in prefix or "</details>" not in suffix:
            raise SystemExit("README router catalog must stay inside its details wrapper")

        for entry in entries:
            config = entry["config"]
            target = temporary_root / config
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / config, target)
        (temporary_root / "docs").mkdir()

        stale = before.replace(
            next(row for row in before.splitlines() if row.startswith("| YOUHUA WR1200JS |")),
            "| Stale fixture | `stale` | Standard | 4.4.198 |",
            1,
        )
        if stale == before:
            raise SystemExit("README catalog fixture row changed")
        readme.write_text(stale, encoding="utf-8")

        catalog_cli = runpy.run_path(str(ROOT / "builder/cli/catalog.py"))
        sync_readmes = catalog_cli["sync_readmes"]
        original_root = sync_readmes.__globals__["ROOT"]
        try:
            sync_readmes.__globals__["ROOT"] = temporary_root
            sync_readmes(entries, development_boards, update=True)
        finally:
            sync_readmes.__globals__["ROOT"] = original_root

        guide = (temporary_root / catalog_cli["PROFILE_GUIDE"]).read_text(encoding="utf-8")
        for entry in entries:
            for profile in entry["profiles"]:
                anchor = f"{entry['id']}-{profile.lower()}"
                if f"### {anchor}\n" not in guide:
                    raise SystemExit(f"Missing generated profile section: {anchor}")
                for relative, link_prefix in (("README.md", ""), ("builder/README.md", "../")):
                    readme_text = (temporary_root / relative).read_text(encoding="utf-8")
                    if f"[{profile}]({link_prefix}{catalog_cli['PROFILE_GUIDE']}#{anchor})" not in readme_text:
                        raise SystemExit(f"{relative} lacks a link to {anchor}")

        after = readme.read_text(encoding="utf-8")
        after_prefix, remainder = after.split(start, 1)
        _, after_suffix = remainder.split(end, 1)
        if after_prefix != prefix or after_suffix != suffix:
            raise SystemExit("README catalog regeneration changed the surrounding wrapper")
        if "Stale fixture" in after or "<details>" not in after_prefix or "</details>" not in after_suffix:
            raise SystemExit("README catalog regeneration did not preserve the collapsible catalog")


def check_registry_schema():
    schema = json.loads((ROOT / "builder/schemas/board-registry-v2.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    registry = json.loads((ROOT / ".internal/firmware/boards/boards.json").read_text(encoding="utf-8"))
    errors = list(validator.iter_errors(registry))
    if errors:
        raise SystemExit(f"Board admission registry violates its schema: {errors[0].message}")

    invalid_registries = []
    candidate = copy.deepcopy(registry)
    candidate["schema_version"] = 3
    invalid_registries.append(candidate)

    candidate = copy.deepcopy(registry)
    candidate["boards"][0]["build_enabled"] = "true"
    invalid_registries.append(candidate)

    candidate = copy.deepcopy(registry)
    candidate["boards"][0]["bundle"].pop("artifact")
    invalid_registries.append(candidate)

    candidate = copy.deepcopy(registry)
    candidate["boards"][0]["id"] = "../outside"
    invalid_registries.append(candidate)

    candidate = copy.deepcopy(registry)
    candidate["boards"][0]["bundle"]["paths"].append(candidate["boards"][0]["bundle"]["paths"][0])
    invalid_registries.append(candidate)

    candidate = copy.deepcopy(registry)
    candidate["boards"][0]["hardware"]["usb_ports"] = -1
    invalid_registries.append(candidate)

    # A port in development must not carry build admission data.
    candidate = copy.deepcopy(registry)
    candidate["development_boards"] = [{
        "id": "fixture", "name": "Fixture", "product": "FIXTURE", "platform": "MT7628",
        "linux": "4.4.302", "documentation": "docs/FIXTURE.md", "config": ".internal/firmware/boards/profiles/archer-c20-v4.config",
        "hardware": {"soc": "MT7628AN"}, "build_enabled": True,
    }]
    invalid_registries.append(candidate)

    candidate = copy.deepcopy(registry)
    candidate["boards"][1]["recipient"] = {"product": candidate["boards"][1]["product"]}
    invalid_registries.append(candidate)

    candidate = copy.deepcopy(registry)
    candidate["boards"][1].pop("product")
    invalid_registries.append(candidate)

    for candidate in invalid_registries:
        if validator.is_valid(candidate):
            raise SystemExit("Board admission schema accepted an invalid registry fixture")

    pending = copy.deepcopy(registry)
    pending["boards"][0]["build_enabled"] = False
    pending["boards"][0]["recipe"] = None
    pending["boards"][0].pop("bundle")
    pending["boards"][0].pop("product")
    if not validator.is_valid(pending):
        raise SystemExit("Board admission schema rejected a pending board without a recipe")


def check_mi4c_status(registry, entries):
    board = next((item for item in registry["boards"] if item["id"] == "mi-4c"), None)
    if board is None or board["build_enabled"] is not True:
        raise SystemExit("Mi Router 4C must remain Builder-enabled after image verification")
    expected_status = (
        "ci-image-verified; stock-bootloader-only; "
        "device-runtime-pending; breed-image-pending"
    )
    if board.get("status") != expected_status:
        raise SystemExit("Mi Router 4C admission status must keep CI, loader and device states separate")
    if board.get("profiles") != ["Standard", "SQM"]:
        raise SystemExit("Mi Router 4C must expose only Standard and SQM")
    expected_run = "https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52545444969"
    if board.get("profile_evidence", {}).get("url") != expected_run:
        raise SystemExit("Mi Router 4C must link to the full Builder image/ZIP verification run")
    if not any(item["id"] == "mi-4c" for item in entries):
        raise SystemExit("Mi Router 4C is absent from the generated Builder catalogue")
    port_notes = (ROOT / "docs/MI-4C-PORT.md").read_text(encoding="utf-8")
    for marker in ("NOT TESTED ON HARDWARE", "stock Xiaomi bootloader", "No installable image"):
        if marker not in port_notes:
            raise SystemExit(f"Mi Router 4C port notes are missing acceptance boundary: {marker}")


def check_archer_c20_status(registry, entries):
    board = next((item for item in registry["boards"] if item["id"] == "archer-c20-v4"), None)
    if board is None or board.get("build_enabled") is not True or board.get("recipe") != "recipient":
        raise SystemExit("Archer C20 v4 must be Builder-enabled with the recipient recipe")
    if any(item.get("id") == "archer-c20-v4" for item in registry.get("development_boards", [])):
        raise SystemExit("Archer C20 v4 must not remain in development_boards")
    if board.get("profiles") != ["Standard", "Performance"]:
        raise SystemExit("Archer C20 v4 must expose Standard and Performance only")
    bundle = board.get("bundle", {})
    if (bundle.get("workflow"), bundle.get("artifact"), bundle.get("release_tag_prefix")) != (
        ".github/workflows/mt7621-recipient-firmware.yml",
        "archer-c20-v4-classic-two-images",
        "archer-c20-v4-classic-build",
    ):
        raise SystemExit("Archer C20 v4 bundle must use its verified two-image recipient artifact")
    hardware = board.get("hardware", {})
    expected_tplink = {
        "hw_id": "0xc200004", "hw_rev": "0x1", "hw_ver_add": "0x4",
        "flash_offset": "0x20000", "fw_length": "0x7a0000",
        "protected_from": "0x7c0000",
    }
    if hardware.get("image_format") != "tplink-v3" or hardware.get("tplink") != expected_tplink:
        raise SystemExit("Archer C20 v4 must retain the stock TP-Link v3 hardware header contract")
    if hardware.get("firmware_limit") != "0x760000" or hardware.get("radio_5g") != "MT7610E":
        raise SystemExit("Archer C20 v4 flash limit or MT7610E radio metadata changed")
    evidence_url = board.get("profile_evidence", {}).get("url", "")
    if not re.fullmatch(
        r"https://github\.com/Andrzej1973/padavan-classic-builder/actions/runs/[1-9][0-9]*",
        evidence_url,
    ):
        raise SystemExit("Archer C20 v4 must link to an image/ZIP CI evidence run")
    entry = next((item for item in entries if item["id"] == "archer-c20-v4"), None)
    if entry is None:
        raise SystemExit("Archer C20 v4 is absent from the generated Builder catalogue")
    record = describe(entry)
    if record.get("image") != {
        "format": "tplink-v3", "artifact": "archer-c20-v4-classic-two-images",
        "recovery": "tp_recovery.bin",
    }:
        raise SystemExit("Archer C20 v4 Builder schema must expose update and recovery image formats")
    if record.get("profiles") != ["Standard", "Performance"]:
        raise SystemExit("Archer C20 v4 Builder entry lost a selectable profile")
    port_notes = (ROOT / "docs/ARCHER-C20-V4-PORT.md").read_text(encoding="utf-8")
    for marker in ("NOT TESTED ON HARDWARE", "stock TP-Link bootloader", "tp_recovery.bin"):
        if marker not in port_notes:
            raise SystemExit(f"Archer C20 v4 port notes are missing acceptance boundary: {marker}")


def check_wr840n_status(registry, entries):
    boards = {item["id"]: item for item in registry["boards"]}
    board, c20 = boards.get("tl-wr840n-v4"), boards["archer-c20-v4"]
    if board is None or board["profiles"] != ["Standard", "Performance"]:
        raise SystemExit("TL-WR840N v4 must expose Standard and Performance only")
    if board["status"] != "image-build-pending; stock-bootloader-only; device-runtime-pending":
        raise SystemExit("TL-WR840N v4 status must keep the image, loader and device states separate")
    hardware = board["hardware"]
    # The stock bootloader of both routers is the same but for the ID and the start of the recovery file.
    expected = {**c20["hardware"]["tplink"], "hw_id": "0x8400004", "recovery_prefix_byte": "0x0"}
    if (hardware.get("image_format"), hardware.get("tplink"), hardware.get("firmware_limit")) != (
            "tplink-v3", expected, "0x760000"):
        raise SystemExit("TL-WR840N v4 must retain the stock TP-Link v3 hardware header contract")
    if hardware.get("radio_5g") != "none" or "WR_BAND_STEERING" not in board["excluded"]:
        raise SystemExit("TL-WR840N v4 has one radio and no Band Steering")
    if not any(item["id"] == "tl-wr840n-v4" for item in entries):
        raise SystemExit("TL-WR840N v4 is absent from the generated Builder catalogue")
    port_notes = (ROOT / "docs/TL-WR840N-V4-PORT.md").read_text(encoding="utf-8")
    for marker in ("NOT TESTED ON HARDWARE", "stock TP-Link bootloader", "tp_recovery.bin"):
        if marker not in port_notes:
            raise SystemExit(f"TL-WR840N v4 port notes are missing acceptance boundary: {marker}")


def main():
    schema = json.loads((ROOT / "builder/schemas/board-v1.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    check_registry_schema()
    validator = Draft202012Validator(schema)
    entries = list(catalog())
    registry = json.loads((ROOT / ".internal/firmware/boards/boards.json").read_text(encoding="utf-8"))
    check_readme_catalog_update_preserves_wrapper(entries, registry.get("development_boards", []))
    check_mi4c_status(registry, entries)
    check_archer_c20_status(registry, entries)
    check_wr840n_status(registry, entries)
    recipient_models = runpy.run_path(
        str(ROOT / "tools/package-rt-ac1200gu-three-images.py")
    )["MODELS"]
    tag_prefixes = {product: metadata[3] for product, metadata in recipient_models.items()}
    tag_prefixes["WR1200JS"] = runpy.run_path(
        str(ROOT / "tools/package-wr1200js-release.py")
    )["RELEASE_TAG_PREFIX"]
    duplicates = [board_id for board_id, count in Counter(
        entry["id"] for entry in entries
    ).items() if count > 1]
    if duplicates:
        raise SystemExit(f"Duplicate Builder board IDs: {duplicates}")

    for entry in entries:
        record = describe(entry)
        if record["release_tag_prefix"] != tag_prefixes.get(record["product"]):
            raise SystemExit(f"{entry['id']} tag prefix differs from its firmware packager")
        for error in validator.iter_errors(record):
            raise SystemExit(f"{entry['id']} {error.json_path}: {error.message}")
        flash = record["flash"]
        if not flash["type"] or not flash["capacity_bytes"] or not flash["firmware_limit_bytes"]:
            raise SystemExit(f"{entry['id']} has incomplete flash metadata")
        if flash["firmware_limit_bytes"] > flash["capacity_bytes"]:
            raise SystemExit(f"{entry['id']} firmware partition exceeds flash capacity")
        if not record["radio_2g"]:
            raise SystemExit(f"{entry['id']} has no 2.4 GHz radio description")
        if entry["id"] == "wr1200js":
            check_wr1200js(record)
        if entry["id"] == "rt-n56u" and record["flash"]["type"] != "parallel-nor":
            raise SystemExit("RT-N56U A1 requires parallel NOR in the Builder catalog")
        for field in ("config", "workflow"):
            if not (ROOT / record[field]).is_file():
                raise SystemExit(f"{entry['id']} references a missing {field}: {record[field]}")

    if not entries:
        raise SystemExit("Builder catalog is empty")
    record = describe(entries[0])
    for broken in (
        {**record, "profiles": []},
        {**record, "profiles": ["All"]},
        {**record, "image": {**record["image"], "format": "bin"}},
        {**record, "excluded_services": ["USBIP", "USBIP"]},
        {**record, "flash": {**record["flash"], "firmware_limit_bytes": 0}},
    ):
        if validator.is_valid(broken):
            raise SystemExit("Builder schema accepted an invalid board record")

    print(f"PASS: {len(entries)} board records, schema negatives, Mi 4C/Archer admission contracts and README wrapper regeneration")


if __name__ == "__main__":
    main()
