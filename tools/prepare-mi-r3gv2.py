#!/usr/bin/env python3
"""Stage and verify the Xiaomi Mi Router 3G v2 Xiaomi U-Boot profile."""

import argparse
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
MODEL = "MI-R3Gv2"
SDK_COMMIT = "c25283e915a2a00a763774dd255b14aff997285e"
BOARDS = Path("trunk/configs/boards")
BOARD = BOARDS / MODEL
DTS = Path("trunk/linux-4.4.x/arch/mips/boot/dts/ralink/mi-r3gv2.dts")
MAC_ANCHOR = "#if defined (BOARD_N14U) || defined (BOARD_N11P)"
RADIO_PROFILE = BOARDS / "WR1200JS/l1profile.dat"


def stage(sdk):
    revision = subprocess.check_output(
        ["git", "-C", str(sdk), "rev-parse", "HEAD"], text=True
    ).strip()
    if revision != SDK_COMMIT:
        raise ValueError(f"Expected SDK {SDK_COMMIT}, found {revision}")

    overlay = ROOT / ".internal/firmware/overlay/padavan-4.4"
    copies = {
        BOARD / name: overlay / BOARD / name
        for name in ("board.h", "board.mk", "kernel-4.4.x.config")
    }
    copies[DTS] = overlay / DTS
    copies[Path("trunk/.config")] = ROOT / ".internal/firmware/boards/profiles/mi-r3gv2.config"
    copies[BOARD / "l1profile.dat"] = sdk / RADIO_PROFILE
    if (sdk / BOARD).exists() or any((sdk / path).exists() for path in copies):
        raise ValueError("Expected an SDK without an already staged board")
    missing = [str(path) for path in copies.values() if not path.is_file()]
    if missing:
        raise ValueError("Missing staging inputs: " + ", ".join(missing))

    radio = (sdk / RADIO_PROFILE).read_text().splitlines()
    required = {"INDEX0=MT7603", "INDEX0_EEPROM_offset=0x0", "INDEX0_EEPROM_size=0x400"}
    if not required.issubset(radio):
        raise ValueError("Unexpected MT7603 EEPROM profile")

    wired = sdk / "trunk/user/rc/ralink.c"
    source = wired.read_text()
    anchor = "get_wired_mac_e2p_offset(int is_wan)\n{\n" + MAC_ANCHOR
    if source.count(anchor) != 1 or "defined (BOARD_MIR3Gv2)" in source:
        raise ValueError("Unexpected wired MAC offset function")
    branch = "#if defined (BOARD_MIR3Gv2)\n\treturn is_wan ? 0xe006 : 0xe000;\n"
    replacement = anchor.replace(MAC_ANCHOR, branch + MAC_ANCHOR.replace("#if", "#elif", 1))

    (sdk / BOARD).mkdir()
    for destination, path in copies.items():
        shutil.copyfile(path, sdk / destination)
    wired.write_text(source.replace(anchor, replacement, 1))
    print(f"Staged {MODEL} for SDK {revision}")


PARTITIONS = {
    "Bootloader": (0x000000, 0x030000),
    "BootEnv": (0x030000, 0x010000),
    "Bdata": (0x040000, 0x010000),
    "Factory": (0x050000, 0x010000),
    "crash": (0x060000, 0x010000),
    "Config": (0x070000, 0x010000),
    "Storage": (0x080000, 0x100000),
    "firmware": (0x180000, 0xE80000),
}
READ_ONLY = {"Bootloader", "BootEnv", "Bdata", "Factory", "crash"}


def verify_dtb(dtb):
    def fdtget(*args):
        return subprocess.check_output(["fdtget", *map(str, args)], text=True).splitlines()

    if fdtget(dtb, "/", "model") != ["Xiaomi Mi Router 3G v2"]:
        raise ValueError("Unexpected Xiaomi DTB model")

    nodes = ["/"]
    actual = {}
    read_only = set()
    for node in nodes:
        nodes.extend(node.rstrip("/") + "/" + child for child in fdtget("-l", dtb, node))
        if not node.rsplit("/", 1)[-1].startswith("partition@"):
            continue
        label, = fdtget(dtb, node, "label")
        if label in actual:
            raise ValueError(f"Duplicate partition {label}")
        reg, = fdtget("-t", "x", dtb, node, "reg")
        actual[label] = tuple(int(cell, 16) for cell in reg.split())
        if "read-only" in fdtget("-p", dtb, node):
            read_only.add(label)

    if actual != PARTITIONS:
        raise ValueError(f"Unexpected Xiaomi U-Boot flash layout: {actual}")
    if read_only != READ_ONLY:
        raise ValueError(f"Unexpected Xiaomi partition write protection: {sorted(read_only)}")
    print("PASS: Xiaomi U-Boot DTB model, flash layout and partition protection")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--verify-dtb", action="store_true")
    args = parser.parse_args()
    try:
        if args.verify_dtb:
            verify_dtb(args.path)
        else:
            stage(args.path.resolve())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"FAIL: {error}") from error
