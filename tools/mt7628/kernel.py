#!/usr/bin/env python3
"""Give an MT7628 board the WR1200JS kernel, with only the hardware exchanged.

    kernel.py check <donor .config> <effective .config> --board X --profile P --output report.json

The option parser and the differences between an MT7621 and a single-core
Ralink SoC come from tools/mt7620/kernel.py.
"""
import argparse
import importlib.util
import json
import re
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "mt7620_kernel", Path(__file__).resolve().parents[1] / "mt7620/kernel.py")
mt7620 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mt7620)
options, set_options, board = mt7620.options, mt7620.set_options, mt7620.board

HARDWARE = {
    # The SDK describes MT7628 as a variant of MT7620: one MIPS 24KEc core.
    "SOC_MT7621": "n", "RALINK_MT7621": "n", "SOC_MT7620": "y",
    "SQUASHFS_DECOMP_MULTI_PERCPU": "n", "SQUASHFS_DECOMP_SINGLE": "y",
    # Ethernet: the LEDE 17.01 frame engine with the built-in 10/100 switch.
    "RAETH": "n", "PHYLIB": "y", "SWCONFIG": "y", "NET_VENDOR_MEDIATEK": "y", "NET_MEDIATEK_RT3050": "y",
    # The SPI, GPIO and watchdog blocks are those of the MT7621, the UART is not.
    "SPI_MT7621": "y", "GPIO_MT7621": "y", "WATCHDOG": "y", "MT7621_WDT": "y",
    "SERIAL_8250_MT6577": "n", "SERIAL_8250_RT288X": "y",
    "NEW_LEDS": "y", "LEDS_CLASS": "y", "LEDS_GPIO": "y", "LEDS_TRIGGERS": "y",
}
# Boards without a PCIe device or a USB port.
NO_PCI = {"PCI": "n"}
# The SDK builds its USB services whenever USB_SUPPORT is set.
NO_USB = {"USB_SUPPORT": "n", "USB": "n", "PHY_MTK_TPHY": "n", "BLK_DEV_SD": "n"}
# 2.4 GHz: the vendor driver of the radio inside the SoC. There is no Band Steering.
RADIO = {
    "FIRST_IF_MT7603E": "n", "FIRST_IF_MT7628": "y",
    "MT7628_AP": "m", "MT7628_AP_LED": "n",
    **{f"MT7628_AP_{name}": "y" for name in ("LLTD", "WDS", "MBSS", "APCLI", "SMART_CARRIER_SENSE", "GREENAP")},
    "RT_MAX_CLIENTS": "64", "RT_80211N_DRAFT3": "y", "RT_READ_MAC_FROM_MTD": "y",
    "RT_DOT11K_RRM": "y", "RT_DOT11R_FT": "y",
}
SINGLE_RADIO = {"SECOND_IF_NONE": "y", "RT_SECOND_IF_MT7612E": "n", "RT_BAND_STEERING": "n"}
# Must survive Kconfig: drivers that depend on the choices above.
REQUIRED = ("BUILTIN_DTB GPIO_SYSFS NETFILTER VLAN_8021Q BRIDGE NET_MEDIATEK_ESW_RT3050 "
            "MTD_SPI_NOR MTD_M25P80 MTD_SPLIT_UIMAGE_FW").split()
EXPLAINED = {
    **mt7620.EXPLAINED,
    "the board has one radio": "RT_SECOND_CARD RT_SECOND_IF_RF_OFFSET RT_SINGLE_SKU",
    "the board has no PCIe device": (
        "DEVPORT PCI_DOMAINS PCI_QUIRKS PCI_DISABLE_COMMON_QUIRKS OF_ADDRESS_PCI OF_PCI OF_PCI_IRQ "
        "GENERIC_PCI_IOMAP NO_GENERIC_PCI_IOPORT_MAP"),
}
# Drivers and file systems that only a USB port can use.
USB_ONLY = re.compile(r"USB|SCSI|EXT[34]_|JBD2|FS_MBCACHE|FUSE_FS|CUSE|V?FAT_|EXFAT_")


def choices(target):
    """Every option that the hardware of this board sets."""
    values = {**HARDWARE, **RADIO}
    if target["radio_5g"] == "none":
        values.update({**SINGLE_RADIO, **NO_PCI})
    if not target["usb_ports"]:
        values.update(NO_USB)
    return {**values, **{key[7:]: value for key, value in target.get("kernel", {}).items()}}


def bind(text, target):
    """Return the board configuration for the prepared WR1200JS configuration."""
    return set_options(text, {**choices(target), "RALINK_BUILTIN_DTB_NAME": f'"{target["dts"]}"'})


def check(expected, actual, target, profile):
    chosen = choices(target)
    explained = {key for keys in EXPLAINED.values() for key in keys.split()} | mt7620.PROFILE_OPTIONS | set(chosen)
    problems = []
    for key, value in sorted(expected.items()):
        if value == "n" or key in explained or key.startswith("MT7603E_"):
            continue
        if target["radio_5g"] == "none" and key.startswith("MT76X2_AP"):
            continue
        if not target["usb_ports"] and USB_ONLY.match(key):
            continue
        present = actual.get(key, "n")
        if present == "n" or (value not in ("y", "m") and present != value):
            problems.append(f"lost against WR1200JS: {key}: {value}, not {present}")
    problems += [f"did not survive Kconfig: {key}: {value}, not {actual.get(key, 'n')}"
                 for key, value in sorted(chosen.items()) if actual.get(key, "n") != value]
    problems += [f"required: {key}" for key in REQUIRED if actual.get(key, "n") == "n"]
    if actual.get("RALINK_BUILTIN_DTB_NAME") != f'"{target["dts"]}"':
        problems.append("another device tree is built in")
    # The SDK sets these from the firmware profile.
    if (actual.get("NET_SCH_CAKE", "n") == "m") != (profile == "SQM"):
        problems.append("CAKE does not match the profile")
    if actual.get("SHORTCUT_FE", "n") == "n":
        problems.append("SHORTCUT_FE is off")
    if problems:
        raise SystemExit("MT7628 kernel options:\n  " + "\n  ".join(problems))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("check",))
    parser.add_argument("donor", type=Path)
    parser.add_argument("effective", type=Path)
    parser.add_argument("--board", required=True)
    parser.add_argument("--profile", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    check(*(options(path.read_text(encoding="utf-8")) for path in (args.donor, args.effective)),
          board(args.board), args.profile)
    args.output.write_text(json.dumps({"board": args.board, "profile": args.profile, "success": True,
                                       "explained_by_hardware": EXPLAINED}, indent=2) + "\n", encoding="utf-8")
    print("PASS: every WR1200JS kernel option is present or explained by the MT7628 hardware")


if __name__ == "__main__":
    main()
