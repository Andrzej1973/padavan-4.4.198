#!/usr/bin/env python3
"""Verify the software-built ASUS RT-AC1200GU Padavan image."""

import argparse
import json
import runpy
import struct
from pathlib import Path


FIRMWARE_BYTES = 0xF70000


def verify(image, romfs, unsquashfs):
    with image.open("rb") as stream:
        header = stream.read(64)
        size = stream.seek(0, 2)
    if len(header) != 64 or not 64 < size <= FIRMWARE_BYTES:
        raise ValueError("Image is outside the ASUS Padavan firmware partition")
    if header[36:48].split(b"\0", 1)[0] != b"RT-AC1200GU":
        raise ValueError("Incorrect Padavan product ID")
    if header[28:32] != bytes([5, 5, 2, 3]):
        raise ValueError("Expected Linux/MIPS/LZMA kernel image")
    load, = struct.unpack_from(">I", header, 16)
    if load != 0x81001000:
        raise ValueError("Expected Padavan MT7621 load address")
    offset, = struct.unpack_from(">I", header, 60)
    if not 64 < offset <= size - 96 or offset % 16:
        raise ValueError("Rootfs offset is outside the image or unaligned for SPI NOR")

    gate = Path(__file__).with_name("iot") / "verify-isolated-trx.py"
    evidence = runpy.run_path(str(gate))["verify"](image, romfs, unsquashfs)
    if evidence["squashfs_offset"] != offset:
        raise ValueError("Rootfs offset does not match the extracted SquashFS")
    return {
        **evidence,
        "model": "RT-AC1200GU",
        "partition_limit": FIRMWARE_BYTES,
        "stock_loader_acceptance_verified": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("romfs", type=Path)
    parser.add_argument("--unsquashfs", default="unsquashfs")
    args = parser.parse_args()
    print(json.dumps(verify(args.image, args.romfs, args.unsquashfs), indent=2))
