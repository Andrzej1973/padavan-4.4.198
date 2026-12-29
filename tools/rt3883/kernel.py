#!/usr/bin/env python3
"""Give the RT3883 board the WR1200JS kernel with its own hardware and services.

    kernel.py check <donor .config> <effective .config> --output report.json

The generic part, the option parser and the differences between an MT7621 and a
single-core Ralink SoC come from tools/mt7620/kernel.py.
"""
import argparse
import importlib.util
import json
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "mt7620_kernel", Path(__file__).resolve().parents[1] / "mt7620/kernel.py")
mt7620 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mt7620)
options, set_options = mt7620.options, mt7620.set_options

DTS = "rt3883-rt-n56u"
HARDWARE = {
    **mt7620.HARDWARE,
    "SOC_MT7620": "n", "SOC_RT3883": "y",
    # One gigabit port of the LEDE 17.01 frame engine driver, wired to an RTL8367M.
    "NET_MEDIATEK_MT7620": "n", "NET_MEDIATEK_RT3883": "y",
    "RTL8367": "y",
    # Parallel NOR flash; there is no SPI flash.
    "MTD_CFI": "y", "MTD_CFI_AMDSTD": "y", "MTD_PHYSMAP_OF": "y",
    "MTD_M25P80": "n", "MTD_SPI_NOR": "n", "SPI": "n",
}
for _key in ("SPI_MT7621", "SPI_RT2880", "REGULATOR", "REGULATOR_FIXED_VOLTAGE", "SWCONFIG"):
    del HARDWARE[_key]
# 5 GHz: rt2860v2 inside the kernel. 2.4 GHz: rt3090. Both drivers define the same
# global names, so the second one has to be a module.
RADIO = {
    "FIRST_IF_NONE": "y", "FIRST_IF_MT7603E": "n", "SECOND_IF_NONE": "y", "RT_SECOND_IF_MT7612E": "n",
    "RT3883_RADIO": "y", "RT_MAX_CLIENTS": "64", "RT_80211N_DRAFT3": "y", "RT_BAND_STEERING": "y",
    "RT_READ_MAC_FROM_MTD": "y", "RA_HW_NAT_WIFI": "n",
    **{f"RT2860V2_AP_{name}": "y" for name in ("LED", "LLTD", "WDS", "MBSS", "APCLI", "GREENAP")},
    "RT3090_AP": "m",
    **{f"RT3090_AP_{name}": "y" for name in ("LED", "LLTD", "WDS", "MBSS", "APCLI", "GREENAP")},
}
# FULLCONENAT consumes the conntrack event notifier. rc loads "option" for the serial
# ports of Huawei, ZTE and Quectel modems.
SERVICES = {**mt7620.SERVICES, "NF_CONNTRACK_EVENTS": "y", "USB_SERIAL_OPTION": "m"}
# Left out of the 8 MiB image by the decision in issue #113.
EXCLUDED = {"USBIP_CORE": "n", "NET_SCH_CAKE": "n"}
REQUIRED = ("BUILTIN_DTB PCI GPIO_SYSFS NETFILTER VLAN_8021Q BRIDGE RT2860V2_AP RALINK_RT3883 "
            "NET_MEDIATEK_MDIO_RT2880 MTD_SPLIT_UIMAGE_FW").split()
EXPLAINED = {
    **mt7620.EXPLAINED,
    "the board has no MT7612E; its two radios use other drivers": (
        "MT76X2_AP RT_SECOND_CARD RT_SECOND_IF_RF_OFFSET RT_SINGLE_SKU"),
    "neither radio driver implements 802.11k or 802.11r": "RT_DOT11K_RRM RT_DOT11R_FT",
    "the board has no SPI device": "SPI_MASTER SPI_MT7621",
    "the RT3883 takes its time from the MIPS counter": "CLKSRC_OF CLKSRC_PROBE",
    "children of the excluded services": "USBIP_HOST USBIP_VHCI_HCD",
}


def choices():
    return {**HARDWARE, **RADIO, **SERVICES, **EXCLUDED}


def bind(text):
    """Return the board configuration for the prepared WR1200JS configuration."""
    return set_options(text, {**choices(), "RALINK_BUILTIN_DTB_NAME": f'"{DTS}"'})


def check(expected, actual, optimize_for_size=False):
    chosen = choices()
    chosen.update(
        CC_OPTIMIZE_FOR_SIZE="y" if optimize_for_size else "n",
        CC_OPTIMIZE_FOR_PERFORMANCE="n" if optimize_for_size else "y",
    )
    explained = {key for keys in EXPLAINED.values() for key in keys.split()} | mt7620.PROFILE_OPTIONS | set(chosen)
    lost = []
    for key, value in sorted(expected.items()):
        if value == "n" or key in explained or key.startswith(("MT7603E_", "MT76X2_AP_")):
            continue
        present = actual.get(key, "n")
        if present == "n" or (value not in ("y", "m") and present != value):
            lost.append(f"  {key}: {value}, not {present}")
    wrong = [f"  {key}: {value}, not {actual.get(key, 'n')}" for key, value in sorted(chosen.items())
             if actual.get(key, "n") != value]
    wrong += [f"  {key}: required" for key in REQUIRED if actual.get(key, "n") == "n"]
    if actual.get("RALINK_BUILTIN_DTB_NAME") != f'"{DTS}"':
        wrong.append("  RALINK_BUILTIN_DTB_NAME")
    if lost or wrong:
        raise SystemExit("\n".join(["Kernel options lost against WR1200JS:", *lost,
                                    "RT3883 options that did not survive Kconfig:", *wrong]))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("check",))
    parser.add_argument("donor", type=Path)
    parser.add_argument("effective", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--optimize-for-size", action="store_true")
    args = parser.parse_args()
    check(*(options(path.read_text(encoding="utf-8")) for path in (args.donor, args.effective)),
          optimize_for_size=args.optimize_for_size)
    args.output.write_text(json.dumps({"board": "RT-N56U", "success": True, "excluded_services": sorted(EXCLUDED),
                                       "explained_by_hardware": EXPLAINED}, indent=2) + "\n", encoding="utf-8")
    print("PASS: every WR1200JS kernel option is present, excluded by decision or explained by the hardware")


if __name__ == "__main__":
    main()
