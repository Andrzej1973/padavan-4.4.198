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
from registry import profile_config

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
# 2.4 GHz: the vendor driver of the radio inside the SoC.
RADIO = {
    "FIRST_IF_MT7603E": "n", "FIRST_IF_MT7628": "y",
    "MT7628_AP": "m", "MT7628_AP_LED": "n",
    **{f"MT7628_AP_{name}": "y" for name in ("LLTD", "WDS", "MBSS", "APCLI", "SMART_CARRIER_SENSE", "GREENAP")},
    "RT_MAX_CLIENTS": "64", "RT_80211N_DRAFT3": "y", "RT_READ_MAC_FROM_MTD": "y",
    "RT_DOT11K_RRM": "y", "RT_DOT11R_FT": "y",
}
SINGLE_RADIO = {"SECOND_IF_NONE": "y", "RT_SECOND_IF_MT7612E": "n", "RT_BAND_STEERING": "n"}
# 5 GHz: the vendor MT7610E driver of SNR-CPE-ME1 on the PCIe bus. RT_BAND_STEERING
# builds the Band Steering code of both drivers; see prepare-steering.py.
MT7610E = {
    "PCI": "y", "SECOND_IF_NONE": "n", "RT_SECOND_IF_MT7612E": "n", "RT_SECOND_IF_MT7610E": "y",
    "RT_SECOND_CARD": "7610", "RT_SECOND_IF_RF_OFFSET": "0x8000", "MT7610_AP": "m",
    **{f"MT7610_AP_{name}": "y" for name in ("LLTD", "MBSS", "WDS", "APCLI", "TEMPERATURE_COMPENSATION")},
}
# Must survive Kconfig: drivers that depend on the choices above.
REQUIRED = ("BUILTIN_DTB GPIO_SYSFS NETFILTER VLAN_8021Q BRIDGE NET_MEDIATEK_ESW_RT3050 "
            "MTD_SPI_NOR MTD_M25P80 MTD_SPLIT_UIMAGE_FW").split()
EXPLAINED = {
    **mt7620.EXPLAINED,
    "only the MT7612E driver declares this option": "RT_SINGLE_SKU",
}
EXPLAINED_SINGLE_RADIO = {
    "the board has one radio": "RT_SECOND_CARD RT_SECOND_IF_RF_OFFSET",
    "the board has no PCIe device": (
        "DEVPORT PCI_DOMAINS PCI_QUIRKS PCI_DISABLE_COMMON_QUIRKS OF_ADDRESS_PCI OF_PCI OF_PCI_IRQ "
        "GENERIC_PCI_IOMAP NO_GENERIC_PCI_IOPORT_MAP"),
}
# Kernel options that nothing uses when the board leaves a service out, and their children.
# The SDK itself drops WireGuard. FS_TOOLS stands for USB drives, so only for boards without USB.
SERVICES = {
    "WIREGUARD": ("WIREGUARD", "NET_UDP_TUNNEL"),
    "FS_TOOLS": ("EXT3_FS EXT4_FS VFAT_FS EXFAT_FS FUSE_FS NLS",
                 r"EXT[34]_\w+|JBD2|FS_MBCACHE|V?FAT_\w+|EXFAT_\w+|CUSE|NLS_\w+|CRC16|LIBCRC32C|CRYPTO_CRC32C"),
    "QOS": ("NET_SCH_HTB NET_SCH_HFSC NET_SCH_TBF NET_SCH_INGRESS NET_CLS_TCINDEX NET_CLS_ROUTE4 NET_CLS_FW "
            "NET_CLS_U32 NET_CLS_FLOW NET_EMATCH NET_ACT_MIRRED NET_ACT_SKBEDIT",
            r"NET_EMATCH_\w+|NET_CLS|NET_CLS_IND|CLS_U32_\w+"),
    "IMQ": ("IMQ NETFILTER_XT_TARGET_IMQ", r"IMQ_\w+"),
    "IFB": ("IFB", ""),
    "XFRM": ("CRYPTO_AUTHENC CRYPTO_ECHAINIV CRYPTO_CBC CRYPTO_CMAC CRYPTO_DES CRYPTO_MD5 CRYPTO_SHA256 "
             "CRYPTO_SHA512 CRYPTO_HMAC CRYPTO_DRBG_MENU",
             r"CRYPTO_(?:RNG|RNG_DEFAULT|DRBG\w*|JITTERENTROPY|NULL)"),
}
# The speed profile of a small flash has no room for data that only helps to read a crash log.
# The build keeps System.map, which names the addresses of such a log.
SPEED = {"KALLSYMS": "n", "IKCONFIG": "n"}
# BUILD_BIN2C is a build tool that only IKCONFIG selects.
SPEED_CHILDREN = {"KALLSYMS_UNCOMPRESSED", "IKCONFIG_PROC", "BUILD_BIN2C"}
# Drivers and file systems that only a USB port can use.
USB_ONLY = re.compile(r"USB|SCSI|EXT[34]_|JBD2|FS_MBCACHE|FUSE_FS|CUSE|V?FAT_|EXFAT_")


def left_out(target):
    """The services of SERVICES that this board does not have."""
    return [name for name in SERVICES
            if name in target["excluded"] and not (name == "FS_TOOLS" and target["usb_ports"])]


def choices(target, speed=False):
    """Every option that the hardware, the services and the profile of this board set."""
    values = {**HARDWARE, **RADIO}
    if target["image_format"] == "tplink-v3":
        # The kernel needs the TP-Link parser built in to locate the root filesystem.
        values["MTD_SPLIT_TPLINK_FW"] = "y"
    if target["radio_5g"] == "none":
        values.update({**SINGLE_RADIO, **NO_PCI})
    elif target["radio_5g"] == "MT7610E":
        values.update({**MT7610E, "RT_BAND_STEERING": "n" if "WR_BAND_STEERING" in target["excluded"] else "y"})
    else:
        raise SystemExit("No MT7628 kernel options for the 5 GHz radio " + target["radio_5g"])
    if not target["usb_ports"]:
        values.update(NO_USB)
    # xt_FULLCONENAT uses the conntrack notifier. The SDK turns it on only for some services.
    values["NF_CONNTRACK_EVENTS"] = "y"
    values.update({key: "n" for name in left_out(target) for key in SERVICES[name][0].split()})
    if speed:
        values.update(SPEED)
    return {**values, **{key[7:]: value for key, value in target.get("kernel", {}).items()}}


def bind(text, target):
    """Return the board configuration for the prepared WR1200JS configuration."""
    speed = "Performance" in target["profiles"] and options(text).get("CC_OPTIMIZE_FOR_SIZE", "n") != "y"
    return set_options(text, {**choices(target, speed), "RALINK_BUILTIN_DTB_NAME": f'"{target["dts"]}"'})


def explanations(target):
    return {**EXPLAINED, **(EXPLAINED_SINGLE_RADIO if target["radio_5g"] == "none" else {})}


def check(expected, actual, target, profile):
    speed = profile == "Performance"
    chosen = choices(target, speed)
    explained = ({key for keys in explanations(target).values() for key in keys.split()}
                 | mt7620.PROFILE_OPTIONS | set(chosen))
    # One of the two is set by the profile; see the end of this function.
    explained |= {"CC_OPTIMIZE_FOR_SIZE", "CC_OPTIMIZE_FOR_PERFORMANCE"} | (SPEED_CHILDREN if speed else set())
    unused = re.compile("|".join(filter(None, (SERVICES[name][1] for name in left_out(target)))) or r"(?!)")
    problems = []
    for key, value in sorted(expected.items()):
        if value == "n" or key in explained or unused.fullmatch(key) or key.startswith("MT7603E_"):
            continue
        if key.startswith("MT76X2_AP"):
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
    if (actual.get("SHORTCUT_FE", "n") == "n") != ("SFE" in target["excluded"]):
        problems.append("SHORTCUT_FE does not match the board services")
    # Small flash: one profile is built for size, the other for speed.
    lines = profile_config(target, profile).read_text(encoding="utf-8").splitlines()
    if (actual.get("CC_OPTIMIZE_FOR_SIZE", "n") == "y") != ("CONFIG_CC_OPTIMIZE_FOR_SIZE=y" in lines):
        problems.append("CC_OPTIMIZE_FOR_SIZE does not match the profile")
    if actual.get("CC_OPTIMIZE_FOR_SIZE", "n") == actual.get("CC_OPTIMIZE_FOR_PERFORMANCE", "n"):
        problems.append("the kernel is optimized neither for size nor for speed")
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
    target = board(args.board)
    donor, effective = (options(path.read_text(encoding="utf-8")) for path in (args.donor, args.effective))
    check(donor, effective, target, args.profile)
    args.output.write_text(json.dumps({"board": args.board, "profile": args.profile, "success": True,
                                       "optimized_for": "size" if effective.get("CC_OPTIMIZE_FOR_SIZE") == "y" else "speed",
                                       "explained_by_hardware": explanations(target)}, indent=2) + "\n", encoding="utf-8")
    print("PASS: every WR1200JS kernel option is present or explained by the MT7628 hardware")


if __name__ == "__main__":
    main()
