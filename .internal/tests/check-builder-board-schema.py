#!/usr/bin/env python3
"""Check Builder board records against the public schema and recipe paths."""
from collections import Counter
import json
import re
import runpy
from pathlib import Path
import sys

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".internal/firmware/boards"))
from board_catalog import catalog, describe


def check_wr1200js(record):
    overlay = ROOT / "overlay/padavan-4.4/trunk"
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


def main():
    schema = json.loads((ROOT / "builder/schemas/board-v1.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    entries = list(catalog())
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

    print(f"PASS: {len(entries)} board records and five negative cases")


if __name__ == "__main__":
    main()
