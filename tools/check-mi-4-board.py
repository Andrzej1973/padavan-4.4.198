#!/usr/bin/env python3
"""Check Xiaomi MI-4 source inputs before configuring the kernel."""
import argparse
import re
from pathlib import Path

BOARD = Path("trunk/configs/boards/MI-4")
DTS = Path("trunk/linux-4.4.x/arch/mips/boot/dts/ralink/mi-4.dts")
PARTITIONS = {
    "Bootloader": (0x0, 0x80000),
    "CFG_Bdata": (0x80000, 0x80000),
    "Factory": (0x100000, 0x80000),
    "kernel_stock": (0x200000, 0x400000),
    "firmware": (0x600000, 0x1400000),
    "Config": (0x1A00000, 0x80000),
    "Storage": (0x1A80000, 0x400000),
}


def require_lines(path, expected):
    lines = path.read_text().splitlines()
    for line in expected:
        key = line.split("=", 1)[0]
        if [value for value in lines if value.startswith(key + "=")] != [line]:
            raise ValueError(f"{path}: expected exactly one assignment {line}")


def check_dts(path):
    source = re.sub(r"/\*.*?\*/|//[^\n]*", "", path.read_text(), flags=re.S)
    if not re.search(r'\bmodel\s*=\s*"Xiaomi 4"\s*;', source):
        raise ValueError(f"{path}: expected Xiaomi 4 model")
    partitions = re.findall(
        r'partition@[\w]+\s*\{\s*label\s*=\s*"([^"]+)"\s*;'
        r"\s*reg\s*=\s*<(0x[0-9a-fA-F]+)\s+(0x[0-9a-fA-F]+)>\s*;",
        source,
    )
    for name, expected in PARTITIONS.items():
        found = [(int(offset, 16), int(size, 16)) for label, offset, size in partitions if label == name]
        if found != [expected]:
            raise ValueError(f"{path}: unexpected {name} partition: {found}")
    offset, size = PARTITIONS["firmware"]
    if any(offset < start + length and start < offset + size
           for name, (start, length) in PARTITIONS.items() if name != "firmware"):
        raise ValueError("firmware overlaps a protected board region")


def check_iot_kernel(config):
    require_lines(config, (
        "CONFIG_MT7603E_RLT_AP_SUPPORT=m",
        "CONFIG_MT7603E_RTMP_PCI_SUPPORT=y",
        "CONFIG_MT7603E_MBSS_SUPPORT=y",
        "CONFIG_BRIDGE=y",
        "CONFIG_NETFILTER=y",
        "CONFIG_NF_CONNTRACK=y",
        "CONFIG_IP_NF_IPTABLES=y",
        "CONFIG_IP_NF_FILTER=y",
        "CONFIG_IP_NF_NAT=y",
        "CONFIG_IP6_NF_IPTABLES=y",
        "CONFIG_IP6_NF_FILTER=y",
    ))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdk", type=Path)
    parser.add_argument("--iot-kernel-config", type=Path,
                        help="Check IoT prerequisites in the effective kernel config")
    args = parser.parse_args()
    require_lines(Path(".internal/firmware/boards/profiles/mi-4.config"), (
        "CONFIG_VENDOR=Ralink", "CONFIG_PRODUCT=MT7621",
        'CONFIG_FIRMWARE_PRODUCT_ID="MI-4"',
    ))
    board = args.sdk / BOARD
    require_lines(board / "board.mk", ("BOARD_NUM_USB_PORTS=0", "CONFIG_BOARD_RAM_SIZE=128"))
    if (board / "board.mk").read_text().splitlines().count("CFLAGS += -DBOARD_MI_4") != 1:
        raise ValueError(f"{board}: expected SDK board macro BOARD_MI_4")
    require_lines(board / "kernel-4.4.x.config", (
        'CONFIG_RALINK_BUILTIN_DTB_NAME="mi-4"', "CONFIG_SOC_MT7621=y",
        "CONFIG_MTD_NAND_MTK=y", "CONFIG_MTD_UBI=y", "CONFIG_MTD_SPLIT_UIMAGE_FW=y",
        "CONFIG_RT_FIRST_CARD=7603", "CONFIG_RT_SECOND_CARD=7612",
        "CONFIG_RT_SECOND_IF_RF_OFFSET=0x8000", "CONFIG_MT76X3_AP=m", "CONFIG_MT76X2_AP=m",
    ))
    require_lines(board / "l1profile.dat", ("INDEX0=MT7603", "INDEX0_EEPROM_offset=0x0"))
    check_dts(args.sdk / DTS)
    print("PASS: MI-4 source identity, NAND layout and radio configuration")
    if args.iot_kernel_config:
        check_iot_kernel(args.iot_kernel_config)
        print("PASS: MI-4 kernel config selects MBSS, bridge, IPv4 filtering and NAT")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        raise SystemExit(f"FAIL: {error}") from error
