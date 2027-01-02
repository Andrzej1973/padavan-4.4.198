#!/usr/bin/env python3
"""Check recipient Standard service selectors against the WR1200JS baseline."""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent / "recipient"))
from registry import BUILDABLE, board as recipient_board

USBLESS = {name for name, board in BUILDABLE.items() if not board["usb_ports"]}
# These profiles name the package selector that the WR1200JS recipe derives.
SHADOWSOCKS_ADDITIVE = {"RT-AC1200GU", "SNR-ME1", "MI-R3Gv2"}
# LPR printing of the MT7620 boards, by the owner's request of 2026-11-07.
LPR = {name for name, board in BUILDABLE.items() if board.get("soc") == "MT7620"}
USB_EXCEPTIONS = {
    "CONFIG_FIRMWARE_ENABLE_USB",
    "CONFIG_FIRMWARE_INCLUDE_HID",
    "CONFIG_FIRMWARE_INCLUDE_UVC",
    "CONFIG_FIRMWARE_INCLUDE_AUDIO",
    "CONFIG_FIRMWARE_INCLUDE_NTFS_3G",
    "CONFIG_FIRMWARE_INCLUDE_U2EC",
    "CONFIG_FIRMWARE_INCLUDE_USBIP",
    # File systems and swap of USB drives.
    "CONFIG_FIRMWARE_INCLUDE_FS_TOOLS",
    "CONFIG_FIRMWARE_ENABLE_FAT",
    "CONFIG_FIRMWARE_ENABLE_EXFAT",
    "CONFIG_FIRMWARE_ENABLE_EXT4",
    "CONFIG_FIRMWARE_ENABLE_FUSE",
    "CONFIG_FIRMWARE_ENABLE_SWAP",
}


def values(path):
    result = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"(CONFIG_FIRMWARE_[A-Za-z0-9_]+)=(.*)", line)
        if match:
            key, value = match.groups()
            if key in result and result[key] != value:
                raise ValueError(f"Conflicting selector {key} in {path}")
            result[key] = value
    return result


def compare(board, candidate):
    baseline = values(ROOT / ".internal/firmware/boards/profiles/wr1200js.config")
    actual = values(candidate)
    expected_product = f'"{board}"'
    if actual.get("CONFIG_FIRMWARE_PRODUCT_ID") != expected_product:
        raise ValueError(f"{board}: Standard profile product ID does not match {expected_product}")

    allowed = {"CONFIG_FIRMWARE_PRODUCT_ID"}
    if board in SHADOWSOCKS_ADDITIVE:
        allowed.add("CONFIG_FIRMWARE_INCLUDE_SHADOWSOCKS")
    if board == "TL_C20-V4" and actual.get("CONFIG_FIRMWARE_INCLUDE_QUIC") == "y":
        # The C20 test profile selects the ngtcp2 backend explicitly.
        allowed.add("CONFIG_FIRMWARE_INCLUDE_QUIC_NGTCP2")
    if board in LPR:
        allowed.add("CONFIG_FIRMWARE_INCLUDE_LPRD")
    if board in USBLESS:
        allowed.update(USB_EXCEPTIONS)
    excluded = {"CONFIG_FIRMWARE_INCLUDE_" + name for name in BUILDABLE[board].get("excluded", [])}
    if any(baseline.get(key) != "y" or actual.get(key, "n") != "n" for key in excluded):
        raise ValueError(f"{board}: the excluded services do not match the registry")
    allowed |= excluded

    differences = {
        key: (baseline.get(key, "n"), actual.get(key, "n"))
        for key in sorted(set(baseline) | set(actual))
        if baseline.get(key, "n") != actual.get(key, "n") and key not in allowed
    }
    if differences:
        detail = ", ".join(f"{key}: WR1200JS={old}, {board}={new}"
                            for key, (old, new) in differences.items())
        raise ValueError(f"{board}: service selectors differ from the WR1200JS Standard baseline: {detail}")

    if board in USBLESS:
        for key in USB_EXCEPTIONS:
            if baseline.get(key, "n") != "y" and actual.get(key, "n") != "n":
                raise ValueError(f"{board}: unexpected USB-related capability selector {key}")
    if board in SHADOWSOCKS_ADDITIVE and actual.get("CONFIG_FIRMWARE_INCLUDE_SHADOWSOCKS") != "y":
        raise ValueError(f"{board}: the recipient Shadowsocks service is missing")

    print(f"PASS {board}: service selectors of {Path(candidate).name} match WR1200JS with documented board differences")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--board", choices=BUILDABLE, required=True)
    parser.add_argument("--config", type=Path)
    args = parser.parse_args()
    try:
        target = recipient_board(args.board)
        for config in [args.config] if args.config else [target["config"], *target["profile_configs"].values()]:
            compare(args.board, config)
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    main()
