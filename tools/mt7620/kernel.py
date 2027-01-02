#!/usr/bin/env python3
"""Give an MT7620 board the WR1200JS kernel, with only the hardware exchanged.

    kernel.py check <donor .config> <effective .config> --board X --profile P --output report.json

bind.py passes the WR1200JS options that the recipe has just prepared, so a
kernel option that WR1200JS gains reaches the MT7620 boards as well.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "recipient"))
from registry import board

OPTION = re.compile(r"^(?:# )?(CONFIG_[A-Za-z0-9_]+)(?:=(.*)| is not set)$")
HARDWARE = {
    # SoC: one MIPS 24KEc core instead of the MT7621 1004Kc pair.
    "SOC_MT7621": "n", "RALINK_MT7621": "n", "SOC_MT7620": "y",
    "SQUASHFS_DECOMP_MULTI_PERCPU": "n", "SQUASHFS_DECOMP_SINGLE": "y",
    # Ethernet: the LEDE 17.01 frame engine and switch driver.
    "RAETH": "n", "PHYLIB": "y", "SWCONFIG": "y", "NET_VENDOR_MEDIATEK": "y", "NET_MEDIATEK_MT7620": "y",
    # SPI flash, console, GPIO and watchdog blocks of the older Ralink family.
    "SPI_MT7621": "n", "SPI_RT2880": "y",
    "SERIAL_8250_MT6577": "n", "SERIAL_8250_RT288X": "y",
    "GPIO_MT7621": "n", "GPIO_RALINK": "y", "MT7621_WDT": "n", "WATCHDOG": "y", "RALINK_WDT": "y",
    "NEW_LEDS": "y", "LEDS_CLASS": "y", "LEDS_GPIO": "y", "LEDS_TRIGGERS": "y",
    "REGULATOR": "y", "REGULATOR_FIXED_VOLTAGE": "y",
    # USB 2.0 host behind the Ralink PHY; MT7620 has no xHCI.
    "USB": "y", "USB_XHCI_HCD": "n", "USB_XHCI_MTK": "n", "PHY_MTK_TPHY": "n",
    "USB_EHCI_HCD": "y", "USB_EHCI_HCD_PLATFORM": "y", "USB_OHCI_HCD": "y", "USB_OHCI_HCD_PLATFORM": "y",
    "PHY_RALINK_USB": "y",
}
# 2.4 GHz: rt2860v2 inside the kernel, with an external LNA (Padavan 3.4 board profile).
# 5 GHz: the same MT7612E module as on WR1200JS.
RADIO = {
    "FIRST_IF_NONE": "y", "FIRST_IF_MT7603E": "n", "RT_SECOND_IF_MT7612E": "y",
    "MI_MINI_RADIO": "y", "MI_MINI_RADIO_RAM_MB": "128", "RT_MEMORY_OPTIMIZATION": "n",
    "RT2860V2_AP_LLTD": "y", "RT2860V2_AP_WDS": "y", "RT2860V2_AP_MBSS": "y",
    "RT2860V2_AP_MBSS_NEW_MBSSID_MODE": "y", "RT2860V2_AP_APCLI": "y", "RT2860V2_AP_GREENAP": "y",
    "INTERNAL_PA_INTERNAL_LNA": "n", "INTERNAL_PA_EXTERNAL_LNA": "y",
    "RT_ATE": "n", "RT_VIDEO_TURBINE": "n", "RA_HW_NAT_WIFI": "n",
    "RT_DOT11K_RRM": "y", "RT_DOT11R_FT": "y", "RT_BAND_STEERING": "y",
}
# MT7620N boards have neither PCIe nor a second radio.
# stage.py declares the last three, because only the Kconfig of the MT7612E driver has them.
SINGLE_RADIO = {"SECOND_IF_NONE": "y", "RT_SECOND_IF_MT7612E": "n", "RT_BAND_STEERING": "n", "PCI": "n",
                "RT_MAX_CLIENTS": "64", "RT_READ_MAC_FROM_MTD": "y", "RT_80211N_DRAFT3": "y"}
# Options of the MT7612E driver and of the PCIe bus.
DUAL_ONLY = {"RT_DOT11K_RRM", "RT_DOT11R_FT", "RT_VIDEO_TURBINE", "RT_ATE"}
# Printing works before any module loads.
SERVICES = {"USB_PRINTER": "y"}
# Must survive Kconfig: drivers that depend on the choices above.
REQUIRED = ("BUILTIN_DTB PCI GPIO_SYSFS NETFILTER VLAN_8021Q BRIDGE NET_MEDIATEK_GSW_MT7620 "
            "RT2860V2_AP MT76X2_AP MT76X2_AP_APCLI MTD_SPLIT_UIMAGE_FW").split()
SECOND_RADIO = {"PCI", "MT76X2_AP", "MT76X2_AP_APCLI"}
PROFILE_OPTIONS = {"NET_SCH_CAKE", "SHORTCUT_FE"}
# Differences from WR1200JS that the MT7620 hardware explains. Anything else fails the check.
EXPLAINED = {
    "one core instead of the MT7621 SMP pair": (
        "SMP SMP_UP NR_CPUS SCHED_SMT TREE_RCU RCU_STALL_COMMON RCU_CPU_STALL_TIMEOUT RCU_FANOUT RCU_FANOUT_LEAF "
        "RPS RFS_ACCEL XPS CPU_RMAP NET_FLOW_LIMIT PADATA CRYPTO_PCRYPT SLUB_CPU_PARTIAL LOG_CPU_MAX_BUF_SHIFT "
        "ARCH_HAS_TICK_BROADCAST GENERIC_CLOCKEVENTS_BROADCAST SYNC_R4K WEAK_ORDERING WEAK_REORDERING_BEYOND_LLSC "
        "MIPS_MT MIPS_MT_SMP MIPS_MT_FPAFF MIPS_PERF_SHARED_TC_COUNTERS SYS_SUPPORTS_SMP SYS_SUPPORTS_SCHED_SMT "
        "SYS_SUPPORTS_MULTITHREADING SYS_SUPPORTS_HOTPLUG_CPU SYS_SUPPORTS_MIPS_CPS"),
    "no MIPS GIC, coherence manager or second-level cache; cache lines as Kconfig sets them": (
        "MIPS_CM MIPS_CPC MIPS_CPS MIPS_GIC MIPS_GIC_IPI CLKSRC_MIPS_GIC MIPS_CPU_SCACHE BOARD_SCACHE "
        "MIPS_L2_CACHE_ER35 MIPS_L1_CACHE_SHIFT_5 CPU_MIPSR2_IRQ_VI CPU_MIPSR2_IRQ_EI"),
    "at most 256 MB of memory, all of it directly mapped": (
        "HIGHMEM SYS_SUPPORTS_HIGHMEM BOUNCE ZONE_DMA ZONE_DMA_FLAG ZONE_DMA_SIZE"),
    "the MT7621 clock and UART drivers select these helpers": "COMMON_CLK HAVE_CLK_PREPARE RATIONAL",
    "settings of the MT7621 Ethernet and USB 3.0 drivers": (
        "RAETH_ESW_CONTROL RAETH_ESW_PORT_WAN RAETH_ESW_PORT_LAN1 RAETH_ESW_PORT_LAN2 RAETH_ESW_PORT_LAN3 "
        "RAETH_ESW_PORT_LAN4 ETH_PAGE_ALLOC_SKB ETH_SKB_ALLOC_SELECT USB_XHCI_PCI"),
    "the board selects its own device tree and radios": (
        "RALINK_BUILTIN_DTB_NAME FIRST_IF_MT7603E MT76X3_AP RT_FIRST_CARD RT_FIRST_IF_RF_OFFSET"),
    "a host path that Kconfig does not store": "DEFCONFIG_LIST",
}
EXPLAINED_SINGLE_RADIO = {
    "the board has one radio and no MediaTek radio module": (
        "RT_SECOND_CARD RT_SECOND_IF_RF_OFFSET RT_SINGLE_SKU"),
    "the SoC has no PCIe": (
        "DEVPORT PCI_DOMAINS PCI_QUIRKS PCI_DISABLE_COMMON_QUIRKS OF_ADDRESS_PCI OF_PCI OF_PCI_IRQ "
        "GENERIC_PCI_IOMAP NO_GENERIC_PCI_IOPORT_MAP USB_EHCI_PCI USB_OHCI_PCI"),
}


def options(text):
    return {match[1][7:]: match[2] if match[2] is not None else "n"
            for match in map(OPTION.match, text.splitlines()) if match}


def set_options(text, values):
    lines = [line for line in text.splitlines()
             if not (match := OPTION.match(line)) or match[1][7:] not in values]
    lines += [f"# CONFIG_{key} is not set" if value == "n" else f"CONFIG_{key}={value}"
              for key, value in values.items()]
    return "\n".join(lines) + "\n"


def choices(target):
    """Every option that the hardware of this board sets."""
    radio = RADIO
    if target["radio_5g"] == "none":
        radio = {key: value for key, value in RADIO.items() if key not in DUAL_ONLY} | SINGLE_RADIO
    return {**HARDWARE, **radio, **SERVICES, **{key[7:]: value for key, value in target.get("kernel", {}).items()}}


def bind(text, target):
    """Return the board configuration for the prepared WR1200JS configuration."""
    return set_options(text, {**choices(target), "RALINK_BUILTIN_DTB_NAME": f'"{target["dts"]}"'})


def explanations(target):
    return {**EXPLAINED, **(EXPLAINED_SINGLE_RADIO if target["radio_5g"] == "none" else {})}


def check(expected, actual, target, profile):
    single = target["radio_5g"] == "none"
    explained = {key for keys in explanations(target).values() for key in keys.split()}
    lost = {}
    for key, value in expected.items():
        if key in PROFILE_OPTIONS or key in HARDWARE or key in RADIO or key in explained or key.startswith("MT7603E_") or value == "n":
            continue
        if single and (key in SINGLE_RADIO or key.startswith("MT76X2_AP")):
            continue
        present = actual.get(key, "n")
        if present == "n" or (value not in ("y", "m") and present != value):
            lost[key] = f"{value}, not {present}"
    if lost:
        raise SystemExit("Kernel options lost against WR1200JS:\n" +
                         "\n".join(f"  {key}: {value}" for key, value in sorted(lost.items())))
    wanted = choices(target)
    wrong = {key for key, value in wanted.items() if actual.get(key, "n") != value}
    wrong |= {key for key in REQUIRED if actual.get(key, "n") == "n" and not (single and key in SECOND_RADIO)}
    # The SDK sets these from the firmware profile.
    if (actual.get("NET_SCH_CAKE", "n") == "m") != (profile == "SQM"):
        wrong.add("NET_SCH_CAKE")
    if actual.get("SHORTCUT_FE", "n") == "n":
        wrong.add("SHORTCUT_FE")
    if wrong:
        raise SystemExit("MT7620 options did not survive Kconfig: " + ", ".join(sorted(wrong)))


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
                                       "explained_by_hardware": explanations(board(args.board))}, indent=2) + "\n", encoding="utf-8")
    print("PASS: every WR1200JS kernel option is present or explained by the MT7620 hardware")


if __name__ == "__main__":
    main()
