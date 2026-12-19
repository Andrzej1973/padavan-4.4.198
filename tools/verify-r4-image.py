#!/usr/bin/env python3
"""Verify the Xiaomi MI-4 Padavan NAND image envelope."""
import argparse
import hashlib
import json
import runpy
import struct
import subprocess
import zlib
from pathlib import Path

HEADER_SIZE = 64
FIRMWARE_LIMIT = 0x1400000
ERASEBLOCK = 128 * 1024


def verify(path):
    with path.open("rb") as image:
        data = image.read(FIRMWARE_LIMIT + 1)
    if not HEADER_SIZE < len(data) <= FIRMWARE_LIMIT:
        raise ValueError("Image exceeds the MI-4 firmware partition or has no payload")
    header = data[:HEADER_SIZE]
    payload = data[HEADER_SIZE:]
    magic, header_crc, _, size, load, entry, payload_crc = struct.unpack_from(">7I", header)
    if (magic, header[28:32], load) != (0x27051956, b"\x05\x05\x02\x03", 0x81001000):
        raise ValueError("Expected a Linux MIPS LZMA kernel image at the MT7621 load address")
    if header[36:48].split(b"\0", 1)[0] != b"MI-4":
        raise ValueError("Expected MI-4 as the Padavan product ID")
    if size != len(payload):
        raise ValueError("uImage payload size does not match the file")
    if zlib.crc32(header[:4] + bytes(4) + header[8:]) != header_crc or zlib.crc32(payload) != payload_crc:
        raise ValueError("uImage header or payload CRC mismatch")
    rootfs, = struct.unpack_from(">I", header, 60)
    if not ERASEBLOCK <= rootfs <= len(data) - 96 or rootfs % ERASEBLOCK:
        raise ValueError("SquashFS offset is outside the payload or unaligned for NAND")
    fs = data[rootfs:]
    if fs[:4] != b"hsqs":
        raise ValueError("Missing SquashFS at the declared offset")
    compression, = struct.unpack_from("<H", fs, 20)
    major, minor = struct.unpack_from("<HH", fs, 28)
    used, = struct.unpack_from("<Q", fs, 40)
    if (compression, major, minor) != (4, 4, 0) or not 96 <= used <= len(fs):
        raise ValueError("Invalid SquashFS 4.0/XZ superblock")
    return {
        "model": "MI-4",
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
        "partition_limit": FIRMWARE_LIMIT,
        "load_address": hex(load),
        "entry_address": hex(entry),
        "rootfs_offset": rootfs,
        "hardware_tested": False,
    }


def verify_romfs(image, romfs, report, unsquashfs="unsquashfs"):
    gate = Path(__file__).with_name("iot") / "verify-isolated-trx.py"
    evidence = runpy.run_path(str(gate))["verify"](image, romfs, unsquashfs)
    if (evidence["image_sha256"], evidence["squashfs_offset"]) != (
        report["sha256"], report["rootfs_offset"]
    ):
        raise ValueError("ROMFS verification disagrees with the NAND envelope")
    report["romfs_entries_verified"] = evidence["all_romfs_entries_verified"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("--romfs", type=Path, help="Compare extraction with the staged ROMFS")
    parser.add_argument("--unsquashfs", default="unsquashfs", help="SquashFS extractor to use")
    args = parser.parse_args()
    try:
        report = verify(args.image)
        if args.romfs:
            verify_romfs(args.image, args.romfs, report, args.unsquashfs)
        print(json.dumps(report, indent=2))
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(f"FAIL: {error}") from error
