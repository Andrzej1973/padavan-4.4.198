#!/usr/bin/env python3
"""Give the SDK board of the Phicomm K2P A1/A2 the flash map of its stock bootloader."""
import argparse
import hashlib
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DTS = Path("trunk/linux-4.4.x/arch/mips/boot/dts/ralink/k2p.dts")
# The SDK file that the overlay copy was made from.
SDK_DTS_SHA256 = "e3874e9a5673bcfc56626b1dbbcec011eedccc149ce9c8ea54aba9ec8c6ad0f5"
# Name: offset, size, read-only.
PARTITIONS = {
    "Bootloader": (0x000000, 0x030000, True),
    "BootEnv": (0x030000, 0x010000, True),
    "Factory": (0x040000, 0x010000, True),
    "permanent_config": (0x050000, 0x050000, True),
    "firmware": (0x0A0000, 0xED0000, False),
    "Config": (0xF70000, 0x010000, False),
    "Storage": (0xF80000, 0x080000, False),
}


def stage(sdk):
    target = sdk / DTS
    if hashlib.sha256(target.read_bytes()).hexdigest() != SDK_DTS_SHA256:
        raise ValueError("The SDK device tree of K2P changed")
    shutil.copyfile(ROOT / ".internal/firmware/overlay/padavan-4.4" / DTS, target)
    # bind.py removes this file after every stage script.
    shutil.copyfile(ROOT / ".internal/firmware/boards/profiles/k2p.config", sdk / "trunk/.config")
    print("Staged the stock flash map of K2P")


def verify_dtb(dtb):
    def fdtget(*args):
        return subprocess.check_output(["fdtget", *map(str, args)], text=True).splitlines()

    nodes, actual = ["/"], {}
    for node in nodes:
        nodes.extend(node.rstrip("/") + "/" + child for child in fdtget("-l", dtb, node))
        if not node.rsplit("/", 1)[-1].startswith("partition@"):
            continue
        label, = fdtget(dtb, node, "label")
        if label in actual:
            raise ValueError(f"Duplicate partition {label}")
        reg, = fdtget("-t", "x", dtb, node, "reg")
        offset, size = (int(cell, 16) for cell in reg.split())
        actual[label] = (offset, size, "read-only" in fdtget("-p", dtb, node))
    if actual != PARTITIONS:
        raise ValueError(f"Unexpected K2P flash map: {actual}")
    print("PASS: K2P flash map and write protection")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--verify-dtb", action="store_true")
    args = parser.parse_args()
    try:
        verify_dtb(args.path) if args.verify_dtb else stage(args.path.resolve())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"FAIL: {error}") from error
