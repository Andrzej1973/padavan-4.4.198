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
DONOR = ROOT / "reference/boards/nilabsent-padavan-ng"
BOARD_FILES = Path("trunk/configs/boards")
DTS = Path("trunk/linux-4.4.x/arch/mips/boot/dts/ralink/rt-ac1200gu.dts")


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

    overlay = ROOT / "overlay/padavan-4.4"
    board.mkdir()
    for path in donor_files:
        shutil.copyfile(path, board / path.name)
    for name in ("board.mk", "kernel-4.4.x.config"):
        shutil.copyfile(overlay / BOARD_FILES / MODEL / name, board / name)
    shutil.copyfile(first_radio, board / "l1profile.dat")
    shutil.copyfile(overlay / DTS, sdk / DTS)
    shutil.copyfile(ROOT / "configs.build/rt-ac1200gu.config", config)
    print(f"Staged {MODEL} for SDK {revision}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdk", type=Path)
    try:
        stage(parser.parse_args().sdk.resolve())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"FAIL: {error}") from error
