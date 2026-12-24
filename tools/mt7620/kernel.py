#!/usr/bin/env python3
"""Give an MT7620 board the WR1200JS kernel, with only the hardware exchanged.

    kernel.py config <sdk> --services <firmware config> --output <.config>
    kernel.py check  <donor .config> <effective .config>

The donor options are the SDK's WR1200JS configuration after the two option
steps of build-padavan-4.4-wr1200js.yml, so a kernel option that WR1200JS gains
reaches the MT7620 boards as well. Until 2026-12-24 Mi Mini started from the
generic rt305x_defconfig and had no NAT, TUN, HTB or IP sets.
"""
import argparse
import re
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github/workflows/build-padavan-4.4-wr1200js.yml"
OPTION = re.compile(r"^(?:# )?(CONFIG_[A-Za-z0-9_]+)(?:=(.*)| is not set)$")
BOARDS = "trunk/configs/boards"
# First lines that identify the two option steps of the recipe.
RECIPE_STEPS = ("trunk/configs/boards/K2P-USB/kernel-4.4.x.config", '"CONFIG_IP_SET": "m"')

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


def options(text):
    return {match[1][7:]: match[2] if match[2] is not None else "n"
            for match in map(OPTION.match, text.splitlines()) if match}


def set_options(text, values):
    lines = [line for line in text.splitlines()
             if not (match := OPTION.match(line)) or match[1][7:] not in values]
    lines += [f"# CONFIG_{key} is not set" if value == "n" else f"CONFIG_{key}={value}"
              for key, value in values.items()]
    return "\n".join(lines) + "\n"


def recipe_programs():
    """Return the two inline programs that prepare the WR1200JS kernel options."""
    text = WORKFLOW.read_text(encoding="utf-8")
    programs = re.findall(r"^ +python3 - <<'PY'\n(.*?)^ +PY$", text, re.M | re.S)
    selected = []
    for marker in RECIPE_STEPS:
        found = [program for program in programs if marker in program]
        if len(found) != 1:
            raise SystemExit(f"WR1200JS kernel option step is missing or duplicated: {marker}")
        selected.append(textwrap.dedent(found[0]))
    return selected


def donor(sdk, services):
    """Run the recipe's option steps on copies; the SDK stays unchanged."""
    with tempfile.TemporaryDirectory() as folder:
        for name in ("WR1200JS", "K2P-USB"):
            relative = Path(BOARDS) / name / "kernel-4.4.x.config"
            target = Path(folder, "padavan-4.4") / relative
            target.parent.mkdir(parents=True)
            target.write_bytes((sdk / relative).read_bytes())
        request = Path(folder, "configs.build/wr1200js.config")
        request.parent.mkdir()
        request.write_bytes(services.read_bytes())
        for program in recipe_programs():
            subprocess.run([sys.executable, "-c", program], cwd=folder, check=True)
        text = Path(folder, "padavan-4.4", BOARDS, "WR1200JS/kernel-4.4.x.config").read_text(encoding="utf-8")
    # trunk/configure switches these from the firmware profile.
    selected = services.read_text(encoding="utf-8").splitlines()
    return set_options(text, {option: "y" if f"CONFIG_FIRMWARE_INCLUDE_{service}=y" in selected else "n"
                              for option, service in (("SHORTCUT_FE", "SFE"), ("WIREGUARD", "WIREGUARD"))})


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    config = commands.add_parser("config")
    config.add_argument("sdk", type=Path)
    config.add_argument("--services", type=Path, required=True)
    config.add_argument("--donor-output", type=Path, required=True)
    config.add_argument("--output", type=Path, required=True)
    check = commands.add_parser("check")
    check.add_argument("donor", type=Path)
    check.add_argument("effective", type=Path)
    args = parser.parse_args()
    if args.command == "config":
        text = donor(args.sdk, args.services)
        args.donor_output.write_text(text, encoding="utf-8", newline="\n")
        args.output.write_text(set_options(text, HARDWARE), encoding="utf-8", newline="\n")
        print("Prepared the MT7620 kernel options from the WR1200JS recipe")
        return
    expected = options(args.donor.read_text(encoding="utf-8"))
    actual = options(args.effective.read_text(encoding="utf-8"))
    explained = {key for keys in EXPLAINED.values() for key in keys.split()}
    lost = {}
    for key, value in expected.items():
        if key in HARDWARE or key in explained or key.startswith("MT7603E_") or value == "n":
            continue
        present = actual.get(key, "n")
        if present == "n" or (value not in ("y", "m") and present != value):
            lost[key] = f"{value}, not {present}"
    if lost:
        raise SystemExit("Kernel options lost against WR1200JS:\n" +
                         "\n".join(f"  {key}: {value}" for key, value in sorted(lost.items())))
    wrong = {key: value for key, value in HARDWARE.items() if actual.get(key, "n") != value}
    if wrong:
        raise SystemExit("MT7620 hardware options did not survive Kconfig: " + ", ".join(sorted(wrong)))
    print("PASS: every WR1200JS kernel option is present or explained by the MT7620 hardware")


if __name__ == "__main__":
    main()
