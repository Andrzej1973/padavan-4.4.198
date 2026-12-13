#!/usr/bin/env python3
"""Check a Padavan MI-MINI TRX against a documented R1CM flash layout."""
import argparse
import hashlib
import struct
import subprocess
import zlib
from pathlib import Path

LAYOUT_LIMITS = {
    "stock-os1": 0xC80000,
    "padavan-firmware": 0xF70000,
}


def check_image(path, layout, verify_romfs=False, required_files=()):
    limit = LAYOUT_LIMITS[layout]
    with path.open("rb") as image:
        data = image.read(limit + 1)
    if not 64 <= len(data) <= limit:
        raise ValueError(f"TRX length falls outside the {layout} envelope")
    magic, header_crc, _, size, load, entry, data_crc = struct.unpack_from(">7I", data)
    if magic != 0x27051956 or data[28:32] != bytes((5, 5, 2, 3)) or data[36:44] != b"MI-MINI\0":
        raise ValueError("Expected a Padavan MI-MINI uImage")
    if size != len(data) - 64:
        raise ValueError("Declared payload length does not match the file")
    header = data[:4] + bytes(4) + data[8:64]
    if zlib.crc32(header) != header_crc or zlib.crc32(data[64:]) != data_crc:
        raise ValueError("uImage CRC mismatch")
    rootfs, = struct.unpack_from(">I", data, 60)
    if not 64 < rootfs <= len(data) - 96 or data[rootfs:rootfs + 4] != b"hsqs":
        raise ValueError("Invalid SquashFS offset")
    block_size, = struct.unpack_from("<I", data, rootfs + 12)
    compression, block_log, _, _, major, minor = struct.unpack_from(
        "<6H", data, rootfs + 20)
    if (compression, major, minor) != (4, 4, 0):
        raise ValueError("Expected SquashFS 4.0 with XZ compression")
    if not 12 <= block_log <= 20 or block_size != 1 << block_log:
        raise ValueError("Invalid SquashFS block size")
    used, = struct.unpack_from("<Q", data, rootfs + 40)
    if not 96 <= used <= len(data) - rootfs:
        raise ValueError("SquashFS extends outside the TRX")
    if verify_romfs or required_files:
        required = {"usr/sbin/httpd", "usr/sbin/p910nd", "usr/sbin/lpd", "www/index.asp"}
        required.update(required_files)
        result = subprocess.run(
            ["unsquashfs", "-ll", "-o", str(rootfs), str(path.resolve())],
            capture_output=True, text=True, check=False,
        )
        if result.returncode:
            raise ValueError(f"Unable to list Mi Mini ROMFS: {result.stderr.strip()}")
        regular = {
            line.split(" squashfs-root/", 1)[1]
            for line in result.stdout.splitlines()
            if line.startswith("-") and " squashfs-root/" in line
        }
        missing = required - regular
        if missing:
            raise ValueError("Missing Mi Mini ROMFS files: " + ", ".join(sorted(missing)))
        print("PASS Mi Mini ROMFS listing: Classic WebUI, p910nd and lpd")

    print(f"PASS {layout} envelope: {len(data)} bytes, load={load:#x}, entry={entry:#x}, "
          f"rootfs={rootfs:#x}, sha256={hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("--layout", choices=LAYOUT_LIMITS, default="stock-os1")
    parser.add_argument("--verify-romfs", action="store_true",
                        help="Require Classic WebUI and RAW/LPR files in the SquashFS listing")
    parser.add_argument("--require-romfs-file", action="append", default=[],
                        metavar="PATH", help="Require a regular file in SquashFS")
    args = parser.parse_args()
    try:
        check_image(args.image, args.layout, args.verify_romfs, args.require_romfs_file)
    except (ValueError, OSError) as error:
        raise SystemExit(f"FAIL: {error}") from error
