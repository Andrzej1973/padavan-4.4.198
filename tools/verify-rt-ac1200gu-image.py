#!/usr/bin/env python3
"""Verify Padavan firmware images against board flash limits."""

import argparse
import json
import runpy
import struct
import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parent / "recipient"))
from registry import BUILDABLE

FIRMWARE_BYTES_BY_MODEL = {
    "SNR-ME1": 0xF70000,
    **{model: int(board["firmware_limit"], 16) for model, board in BUILDABLE.items()},
}


def verify(image, romfs, unsquashfs, model="RT-AC1200GU"):
    partition_limit = FIRMWARE_BYTES_BY_MODEL[model]
    with image.open("rb") as stream:
        header = stream.read(64)
        size = stream.seek(0, 2)
    if len(header) != 64 or not 64 < size <= partition_limit:
        raise ValueError("Image is outside the Padavan firmware partition")
    if header[36:48].split(b"\0", 1)[0] != model.encode("ascii"):
        raise ValueError("Incorrect Padavan product ID")
    if header[28:32] != bytes([5, 5, 2, 3]):
        raise ValueError("Expected Linux/MIPS/LZMA kernel image")
    load, = struct.unpack_from(">I", header, 16)
    soc = BUILDABLE.get(model, {}).get("soc", "MT7621")
    if load != {"MT7621": 0x81001000, "MT7620": 0x80000000, "MT7628": 0x80000000, "RT3883": 0x80000000}[soc]:
        raise ValueError(f"Expected the Padavan {soc} load address")
    offset, = struct.unpack_from(">I", header, 60)
    alignment = 128 * 1024 if BUILDABLE.get(model, {}).get("nand") else 16
    if not 64 < offset <= size - 96 or offset % alignment:
        raise ValueError("Rootfs offset is outside the image or unaligned for the board flash")

    gate = Path(__file__).with_name("iot") / "verify-isolated-trx.py"
    evidence = runpy.run_path(str(gate))["verify"](image, romfs, unsquashfs)
    if evidence["squashfs_offset"] != offset:
        raise ValueError("Rootfs offset does not match the extracted SquashFS")
    return {
        **evidence,
        "model": model,
        "partition_limit": partition_limit,
        "stock_loader_acceptance_verified": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("romfs", type=Path)
    parser.add_argument("--unsquashfs", default="unsquashfs")
    parser.add_argument("--model", choices=FIRMWARE_BYTES_BY_MODEL, default="RT-AC1200GU")
    args = parser.parse_args()
    print(json.dumps(verify(args.image, args.romfs, args.unsquashfs, args.model), indent=2))
