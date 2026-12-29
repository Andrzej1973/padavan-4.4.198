#!/usr/bin/env python3
"""Stage the ASUS RT-AC1200GU board in the pinned Padavan SDK."""

import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

MODEL = "RT-AC1200GU"
SDK_COMMIT = "c25283e915a2a00a763774dd255b14aff997285e"
ROOT = Path(__file__).resolve().parents[1]
DONOR = ROOT / ".internal/firmware/reference/boards/nilabsent-padavan-ng"
BOARD_FILES = Path("trunk/configs/boards")
DTS = Path("trunk/linux-4.4.x/arch/mips/boot/dts/ralink/rt-ac1200gu.dts")


PARTITIONS = {
    "Bootloader": (0x00000, 0x30000),
    "Config": (0x30000, 0x10000),
    "Factory": (0x40000, 0x10000),
    "firmware": (0x50000, 0xF70000),
    "Storage": (0xFC0000, 0x40000),
}


def verify_dtb(dtb):
    def fdtget(*args):
        return subprocess.check_output(["fdtget", *map(str, args)], text=True).splitlines()

    if fdtget(dtb, "/", "model") != ["ASUS RT-AC1200GU"]:
        raise ValueError("Unexpected ASUS DTB model")
    nodes = ["/"]
    actual = {}
    for node in nodes:
        children = fdtget("-l", dtb, node)
        nodes.extend(node.rstrip("/") + "/" + child for child in children)
        if not node.rsplit("/", 1)[-1].startswith("partition@"):
            continue
        label, = fdtget(dtb, node, "label")
        if label in actual:
            raise ValueError(f"Duplicate partition {label}")
        actual[label] = tuple(int(cell, 16) for cell in fdtget("-t", "x", dtb, node, "reg")[0].split())
        if label in ("Bootloader", "Factory") and "read-only" not in fdtget("-p", dtb, node):
            raise ValueError(f"{label} lacks read-only protection")
    if actual != PARTITIONS:
        raise ValueError(f"Unexpected ASUS flash layout: {actual}")
    print("PASS: ASUS compiled DTB flash layout and read-only Bootloader/Factory")


def prepare_wired_mac(source):
    anchor = 'get_wired_mac_e2p_offset(int is_wan)\n{\n#if defined (BOARD_N14U) || defined (BOARD_N11P)'
    if source.count(anchor) != 1 or 'defined (BOARD_AC1200GU)' in source:
        raise ValueError("Unexpected ASUS RC MAC-offset source")
    replacement = anchor.replace(
        '#if ', '#if defined (BOARD_AC1200GU)\n\treturn is_wan ? 0xe006 : 0xe000;\n#elif ', 1
    )
    return source.replace(anchor, replacement, 1)


def stage(sdk):
    revision = subprocess.check_output(
        ["git", "-C", str(sdk), "rev-parse", "HEAD"], text=True
    ).strip()
    if revision != SDK_COMMIT:
        raise ValueError(f"Expected SDK {SDK_COMMIT}, found {revision}")
    board = sdk / BOARD_FILES / MODEL
    config = sdk / "trunk/.config"
    if board.exists() or config.exists() or (sdk / DTS).exists():
        raise ValueError("Expected an unstaged SDK")

    donor_board = BOARD_FILES / "ASUS" / MODEL
    manifest = json.loads((DONOR / "SOURCE.json").read_text())
    hashes = {entry["path"]: entry["sha256"] for entry in manifest["files"]}
    donor_files = [DONOR / donor_board / "board.h"]
    for path in donor_files:
        key = path.relative_to(DONOR.parent).as_posix()
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes.get(key):
            raise ValueError(f"Donor file hash mismatch: {path}")

    # The SDK uses the same MT7603E profile layout for the first radio.
    # The second radio is configured by CONFIG_RT_SECOND_IF_RF_OFFSET.
    first_radio = sdk / BOARD_FILES / "WR1200JS/l1profile.dat"
    required = {"INDEX0=MT7603", "INDEX0_EEPROM_offset=0x0", "INDEX0_EEPROM_size=0x400"}
    if not required.issubset(first_radio.read_text().splitlines()):
        raise ValueError("MT7603E device profile does not match the ASUS EEPROM contract")

    ralink = sdk / "trunk/user/rc/ralink.c"
    wired_mac = prepare_wired_mac(ralink.read_text())

    overlay = ROOT / ".internal/firmware/overlay/padavan-4.4"
    board.mkdir()
    for path in donor_files:
        shutil.copyfile(path, board / path.name)
    for name in ("board.mk", "kernel-4.4.x.config"):
        shutil.copyfile(overlay / BOARD_FILES / MODEL / name, board / name)
    shutil.copyfile(first_radio, board / "l1profile.dat")
    shutil.copyfile(overlay / DTS, sdk / DTS)
    shutil.copyfile(ROOT / ".internal/firmware/boards/profiles/rt-ac1200gu.config", config)
    ralink.write_text(wired_mac)
    print(f"Staged {MODEL} for SDK {revision}")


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
