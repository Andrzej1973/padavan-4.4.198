#!/usr/bin/env python3
"""Turn a verified Padavan TRX into the image of a TP-Link bootloader.

    tplink_image.py build  --board X <image.trx> <image.bin> <recovery.bin>
    tplink_image.py verify --board X <image.trx> <image.bin> <recovery.bin> [--output report.json]

--audit image.json points the audit of the TRX at the image that is delivered.

The stock U-Boot of the MT7628 TP-Link boards does not start a uImage. It wants
a 512-byte header of version 3 at 0x20000. The layout of the header and its
MD5 salt are those of OpenWrt mktplinkfw2.c (GPL-2.0), the values those of
OpenWrt tplink_archer-c20-v4 and tplink_tl-wr840n-v4 and of Padavan 3.4
TPLINK/TL_C20-V4 and TPLINK/TL_WR840N-V4.

- image.bin is the update for the web page: header, kernel, SquashFS;
- recovery.bin is for the TFTP recovery of U-Boot (tp_recovery.bin). U-Boot
  takes the flash contents from 0x0, so 128 KiB that it skips come first, and
  the rest of the firmware area is filled with 0xff.
"""
import argparse
import hashlib
import json
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "recipient"))
from registry import board

HEADER = struct.Struct("<I48s3I16sI16sI9IH6B364s")
FIELDS = ("version text hw_id hw_rev hw_ver_add md5 zero1 md5_2 ones load entry fw_length kernel_ofs kernel_len "
          "rootfs_ofs rootfs_len boot_ofs boot_len mark sver_hi sver_lo magic ver_hi ver_mid ver_lo pad").split()
# Big-endian on the flash; only the header version, the load address and the entry point are little-endian.
BIG = ("hw_id hw_rev hw_ver_add zero1 ones fw_length kernel_ofs kernel_len rootfs_ofs rootfs_len "
       "boot_ofs boot_len").split()
SALT = bytes.fromhex("dcd73aa5c39598fbdcf9e7f40eae4737")
MD5_OFFSET = 0x40
UIMAGE = struct.Struct(">7I4B32s")
# rc and httpd read the version and the product ID of a uImage here. In the
# TP-Link header these bytes are the unused end of the version text.
IDENTITY = slice(0x20, 0x30)


def fail(message):
    raise SystemExit("TP-Link image: " + message)


def swap(value):
    return int.from_bytes(value.to_bytes(4, "little"), "big")


def layout(product):
    target = board(product)
    if target["image_format"] != "tplink-v3":
        fail(f"{product} has no TP-Link bootloader")
    facts = {key: int(value, 16) for key, value in target["tplink"].items()}
    if not 0 < target["limit"] <= facts["fw_length"]:
        fail("the image limit exceeds the recovery firmware area or is empty")
    if not 0 <= facts.setdefault("recovery_prefix_byte", 0xff) <= 0xff:
        fail("the recovery prefix fill must fit in one byte")
    if facts["flash_offset"] + facts["fw_length"] > facts["protected_from"]:
        fail("the recovery file reaches the settings or the calibration")
    return target, facts


def read_trx(data, product):
    """The kernel, the root file system and the header facts of a checked TRX."""
    magic, header_crc, _, size, load, entry, data_crc, *kind, name = UIMAGE.unpack_from(data)
    if magic != 0x27051956 or zlib.crc32(data[:4] + bytes(4) + data[8:64]) != header_crc:
        fail("the TRX header is damaged")
    if 64 + size != len(data) or zlib.crc32(data[64:]) != data_crc:
        fail("the TRX contents are damaged")
    if name[4:16].split(b"\0")[0] != product.encode():
        fail("the TRX is for another board")
    offset, = struct.unpack_from(">I", data, 60)
    if data[offset:offset + 4] != b"hsqs":
        fail("the TRX has no SquashFS at its recorded offset")
    return data[64:offset], data[offset:], load, entry, name[:16]


def digest(image):
    return hashlib.md5(image[:MD5_OFFSET] + SALT + image[MD5_OFFSET + 16:]).digest()


def compose(trx, product):
    """The image for the web page, and the parts that it is made of."""
    target, facts = layout(product)
    kernel, rootfs, load, entry, identity = read_trx(trx, product)
    rootfs_ofs = (HEADER.size + len(kernel) + 3) & ~3
    length = rootfs_ofs + len(rootfs)
    if length > target["limit"]:
        fail(f"{length} bytes do not fit the firmware partition of {target['limit']}")
    text = b"ver. 2.0\0".ljust(IDENTITY.start - 4, b"\xff") + identity
    values = {
        "version": 3, "text": text.ljust(48, b"\xff"), "hw_id": facts["hw_id"], "hw_rev": facts["hw_rev"],
        "hw_ver_add": facts["hw_ver_add"], "md5": SALT, "zero1": 0, "md5_2": b"\xff" * 16, "ones": 0xffffffff,
        "load": load, "entry": entry, "fw_length": facts["fw_length"], "kernel_ofs": HEADER.size,
        "kernel_len": len(kernel), "rootfs_ofs": rootfs_ofs, "rootfs_len": len(rootfs), "boot_ofs": 0, "boot_len": 0,
        "mark": 0xaa55, "sver_hi": 1, "sver_lo": 0, "magic": 0xa5, "ver_hi": 0, "ver_mid": 0, "ver_lo": 0,
        "pad": b"\xff" * 364,
    }
    for key in BIG:
        values[key] = swap(values[key])
    image = bytearray(HEADER.pack(*(values[key] for key in FIELDS)))
    image += kernel.ljust(rootfs_ofs - HEADER.size, b"\xff") + rootfs
    image[MD5_OFFSET:MD5_OFFSET + 16] = digest(bytes(image))
    return bytes(image)


def recovery(image, product):
    """The same image over the whole firmware area of the stock layout, with its own MD5."""
    _, facts = layout(product)
    whole = bytearray(image.ljust(facts["fw_length"], b"\xff"))
    whole[MD5_OFFSET:MD5_OFFSET + 16] = SALT
    whole[MD5_OFFSET:MD5_OFFSET + 16] = digest(bytes(whole))
    return bytes([facts["recovery_prefix_byte"]]) * facts["flash_offset"] + bytes(whole)


def header(image):
    values = dict(zip(FIELDS, HEADER.unpack_from(image)))
    for key in BIG:
        values[key] = swap(values[key])
    return values


def inspect(image, product, trx):
    """Check an image from its bytes, as the bootloader and the kernel read them."""
    target, facts = layout(product)
    kernel, rootfs, load, entry, identity = read_trx(trx, product)
    head = header(image)
    checks = {
        "header_version": head["version"] == 3,
        "hardware": (head["hw_id"], head["hw_rev"], head["hw_ver_add"]) == (
            facts["hw_id"], facts["hw_rev"], facts["hw_ver_add"]),
        "firmware_area": head["fw_length"] == facts["fw_length"] >= target["limit"],
        "no_bootloader": head["boot_ofs"] == head["boot_len"] == 0,
        "marks": (head["zero1"], head["ones"], head["mark"], head["magic"]) == (0, 0xffffffff, 0xaa55, 0xa5),
        "addresses": (head["load"], head["entry"]) == (load, entry) and load == 0x80000000 < entry,
        "kernel": image[head["kernel_ofs"]:][:head["kernel_len"]] == kernel and head["kernel_ofs"] == 512,
        "rootfs": image[head["rootfs_ofs"]:][:head["rootfs_len"]] == rootfs and rootfs[:4] == b"hsqs",
        "identity": image[IDENTITY] == identity,
        "md5": image[MD5_OFFSET:MD5_OFFSET + 16] == digest(image),
        # LZMA: the properties byte, the dictionary and the size of the unpacked kernel.
        "lzma_kernel": kernel[0] == 0x5d and 0x200000 < int.from_bytes(kernel[5:13], "little") < 0x2000000,
    }
    wrong = [name for name, good in checks.items() if not good]
    if wrong:
        fail("failed checks: " + ", ".join(wrong))
    return head, checks


def verify(trx, image, rescue, product):
    target, facts = layout(product)
    head, checks = inspect(image, product, trx)
    if len(image) != head["rootfs_ofs"] + head["rootfs_len"] or len(image) > target["limit"]:
        fail("the update has a wrong length")
    start = facts["flash_offset"]
    prefix_byte = bytes([facts["recovery_prefix_byte"]])
    if len(rescue) != start + facts["fw_length"] or rescue[:start].strip(prefix_byte):
        fail("the recovery file does not cover the area behind the bootloader")
    inspect(rescue[start:], product, trx)
    if rescue[start:start + MD5_OFFSET] != image[:MD5_OFFSET] or \
            rescue[start + MD5_OFFSET + 16:start + len(image)] != image[MD5_OFFSET + 16:] or \
            rescue[start + len(image):].strip(b"\xff"):
        fail("the recovery file holds another firmware")
    return {
        "board": product, "success": True, "format": "TP-Link header version 3", "checks": sorted(checks),
        "hw_id": f"{head['hw_id']:#x}", "hw_rev": head["hw_rev"], "hw_ver_add": head["hw_ver_add"],
        "flash_offset": f"{start:#x}", "partition_limit": target["limit"], "image_bytes": len(image),
        "free_bytes": target["limit"] - len(image), "kernel_bytes": head["kernel_len"],
        "rootfs_bytes": head["rootfs_len"], "load": f"{head['load']:#x}", "entry": f"{head['entry']:#x}",
        "image_sha256": hashlib.sha256(image).hexdigest(), "trx_sha256": hashlib.sha256(trx).hexdigest(),
        "recovery_bytes": len(rescue), "recovery_sha256": hashlib.sha256(rescue).hexdigest(),
        "hardware_tested": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("build", "verify"))
    parser.add_argument("trx", type=Path)
    parser.add_argument("image", type=Path)
    parser.add_argument("recovery", type=Path)
    parser.add_argument("--board", required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--audit", type=Path)
    args = parser.parse_args()
    trx = args.trx.read_bytes()
    if args.command == "build":
        image = compose(trx, args.board)
        args.image.write_bytes(image)
        args.recovery.write_bytes(recovery(image, args.board))
    report = verify(trx, args.image.read_bytes(), args.recovery.read_bytes(), args.board)
    if args.output:
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if args.audit:
        audit = json.loads(args.audit.read_text(encoding="utf-8"))
        if audit.get("model") != args.board or audit.get("image_sha256") != report["trx_sha256"]:
            fail("the audit belongs to another TRX")
        audit.update(trx_sha256=audit["image_sha256"], trx_bytes=audit["image_bytes"],
                     image_sha256=report["image_sha256"], image_bytes=report["image_bytes"],
                     recovery_sha256=report["recovery_sha256"])
        args.audit.write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(f"PASS {args.board}: TP-Link image of {report['image_bytes']} bytes, {report['free_bytes']} free")


if __name__ == "__main__":
    main()
