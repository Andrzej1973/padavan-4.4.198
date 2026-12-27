#!/usr/bin/env python3
"""Give the prepared WR1200JS tree the kernel half of the ASUS RT-N56U A1.

    stage.py <padavan tree>

The tree must be prepared for a Linux 4.4.302 board with replay.py. The pinned
Padavan 3.4 sources must be checked out in amnezia-source.
- Ethernet: the LEDE 17.01 frame engine driver.
- Switch: the Padavan 3.4 RTL8367M driver, whose /dev/rtl8367 rc and httpd know.
- 5 GHz: rt2860v2 with the Linux 4.4 port of the Mi Mini, bound to the RT3883.
- 2.4 GHz: the PCI driver of the same vendor code base, built as rt3090_ap.ko.
- Band Steering: both drivers get the prepared WR1200JS code.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kernel as kernel_options

ROOT = HERE.parents[1]
PORT = ROOT / "overlay/padavan-4.4/candidates/mi-mini"
BUNDLE = PORT / "mi-mini-port-bundle"
DONOR = ROOT / "amnezia-source"
RADIO_5G = "trunk/proprietary/rt_wifi/rtsoc/2.7.X.X/rt2860v2"
RADIO_2G = "trunk/proprietary/rt_wifi/rtpci/2.7.X.X"
SWITCH = "trunk/linux-3.4.x/drivers/net/rtl8367"
WIRELESS = "drivers/net/wireless/mediatek"
KICK_BEFORE = """					pEntry->ContinueTxFailCnt, pAd->ApCfg.EntryLifeCheck));
			}
		}

		if (bDisconnectSta)
"""
# The same place and condition as in mt76x2 ap/ap.c.
KICK_AFTER = """					pEntry->ContinueTxFailCnt, pAd->ApCfg.EntryLifeCheck));
			}
		}
#ifdef BAND_STEERING
		else if (pAd->ApCfg.BndStrgTable.bEnabled == TRUE)
		{
			if (BndStrg_IsClientStay(pAd, pEntry) == FALSE)
				bDisconnectSta = TRUE;
		}
#endif /* BAND_STEERING */

		if (bDisconnectSta)
"""


def edit(path, *changes):
    """Apply (old, new, count) changes; every count must match."""
    text = path.read_text(encoding="latin-1")
    for old, new, count in changes:
        if text.count(old) != count:
            raise SystemExit(f"Expected {count} of {old!r} in {path.name}, found {text.count(old)}")
        text = text.replace(old, new)
    path.write_text(text, encoding="latin-1", newline="\n")


def script(path, *arguments):
    return subprocess.run([sys.executable, "-B", str(path), *map(str, arguments)],
                          check=True, stdout=subprocess.PIPE, text=True).stdout


def apply(tree, patch):
    # Outside any repository, git apply works on the current directory. Inside one it
    # skips the files of an untracked subdirectory and still succeeds.
    subprocess.run(["git", "apply", str(patch)], cwd=tree, check=True,
                   env={**os.environ, "GIT_CEILING_DIRECTORIES": str(tree.parent)})


def ethernet(kernel, work):
    driver = Path(script(PORT / "stage-mimini-lede-ethernet.py", work / "ethernet").splitlines()[-1])
    shutil.copytree(driver, kernel / "drivers/net/ethernet/mediatek", dirs_exist_ok=True)
    # arch/mips treats warnings as errors.
    path = kernel / "arch/mips/pci/pci-rt3883.c"
    text = path.read_text(encoding="utf-8")
    if len(re.findall(r"\bflags\b", text)) == text.count("\tunsigned long flags;\n"):
        path.write_text(text.replace("\tunsigned long flags;\n", ""), encoding="utf-8", newline="\n")


def switch(kernel):
    target = kernel / "drivers/net/rtl8367"
    shutil.copytree(DONOR / SWITCH, target, ignore=shutil.ignore_patterns("api_8367b", "mt7530_mcm.*", "ralink_mdio.*"))
    shutil.copyfile(HERE / "rtl8367.Kconfig", target / "Kconfig")
    shutil.copyfile(HERE / "ralink_gpio.h", target / "ralink_gpio.h")
    edit(target / "ralink_smi.c",
         ("#include <ralink/ralink_gpio.h>", '#include "ralink_gpio.h"', 1),
         ("	g_gpio_sck = gpio_sck;\n",
          "	g_gpio_sck = gpio_sck;\n\n"
          '	if (gpio_request(gpio_sda, "rtl8367 data") || gpio_request(gpio_sck, "rtl8367 clock"))\n'
          '		printk(KERN_ERR "rtl8367: the management GPIOs are not available\\n");\n', 1))
    # rc and httpd of the SDK look for the interface header next to the RAETH driver.
    shutil.copyfile(target / "rtl8367_ioctl.h", kernel / "drivers/net/ethernet/raeth/rtl8367c/rtl8367_ioctl.h")
    edit(kernel / "drivers/net/Makefile",
         ("obj-$(CONFIG_WLAN) += wireless/\n", "obj-$(CONFIG_RTL8367) += rtl8367/\nobj-$(CONFIG_WLAN) += wireless/\n", 1))
    edit(kernel / "drivers/net/Kconfig",
         ('source "drivers/net/plip/Kconfig"\n',
          'source "drivers/net/rtl8367/Kconfig"\n\nsource "drivers/net/plip/Kconfig"\n', 1))


def radio_5g(kernel, target, work):
    candidate = work / "rt2860v2"
    shutil.copytree(DONOR / RADIO_5G, candidate)
    apply(candidate, BUNDLE / "radio-source.diff")
    platform = candidate / "os/linux/rt3883_platform.c"
    shutil.copyfile(BUNDLE / "new-files/os/linux/mi_mini_platform.c", platform)
    shutil.copyfile(BUNDLE / "new-files/rt2860v2-ap.Kconfig", candidate / "rt2860v2-ap.Kconfig")
    edit(platform,
         ("/* MI-MINI platform attachment candidate. No hardware/runtime validation yet. */",
          "/* RT3883 radio of the ASUS RT-N56U A1. Not verified on a router. */", 1),
         ("CONFIG_SOC_MT7620", "CONFIG_SOC_RT3883", 1),
         ("MI-MINI candidate requires a built-in MT7620", "The RT3883 radio requires a built-in RT3883", 1),
         ("/* MT7620 WMAC aperture: checked before mapping or vendor attachment.\n"
          "\t * See MI-MINI-DT-RESOURCE-REFERENCE-2026-11-07.json. This does not\n"
          "\t * establish clock/reset/pinctrl or calibration ownership. */",
          "/* WMAC registers of the RT3883 (LEDE 17.01 rt3883.dtsi). */", 1),
         ("xiaomi,mi-mini-mt7620-radio", "padavan,rt3883-radio", 1),
         ('"mi-mini-mt7620-radio"', '"rt3883-radio"', 1))
    edit(candidate / "Makefile",
         ("# Built-in MT7620 candidate; requires integration into an MT7620 kernel.",
          "# 5 GHz radio of the RT3883, built into the kernel.", 1),
         ("obj-$(CONFIG_MI_MINI_RADIO) += rt2860v2_ap.o", "obj-$(CONFIG_RT3883_RADIO) += rt2860v2_ap.o", 1),
         ("os/linux/mi_mini_platform.o", "os/linux/rt3883_platform.o", 1))
    with (candidate / "Makefile").open("a", encoding="utf-8", newline="\n") as makefile:
        makefile.write("\nEXTRA_CFLAGS += -DCONFIG_RALINK_RAM_SIZE=128\n")
    edit(candidate / "os/linux/rt_proc.c", ("owns /proc/mt7620", "owns /proc/rt3883", 1))
    script(PORT / "prepare-rbus-checked-stop.py", candidate)
    script(PORT / "transplant-band-steering.py", candidate, kernel / WIRELESS / "mt76x2")
    # On this board rt2860v2 serves 5 GHz, where the steering code also drops weak clients.
    edit(candidate / "ap/ap.c", (KICK_BEFORE, KICK_AFTER, 1))
    # The shared port code reports failures as the Mi Mini.
    edit(candidate / "common/ee_flash.c", ('"MI-MINI: ', '"RT-N56U: ', 3))
    edit(candidate / "common/rtmp_init_inf.c", ('"MI-MINI: ', '"RT-N56U: ', 1))
    edit(candidate / "os/linux/rt_linux.c", ('"mi-mini: ', '"RT-N56U: ', 3))
    shutil.copytree(candidate, target / "rt2860v2")


def radio_2g(kernel, target, work):
    candidate = work / "rt3090"
    shutil.copytree(DONOR / RADIO_2G / "rtpci", candidate)
    apply(candidate, HERE / "rt3090-factory.patch")
    recipe = DONOR / RADIO_2G / "rt3090_ap"
    for name in ("Makefile", "Kconfig"):
        shutil.copyfile(recipe / name, candidate / name)
    makefile = candidate / "Makefile"
    text = makefile.read_text(encoding="utf-8").replace("$(RT_DRV_PATH)/", "")
    makefile.write_text(text, encoding="utf-8", newline="\n")
    edit(makefile,
         ("RT_DRV_DIR  := rt3090\nRT_DRV_PATH := ../$(RT_DRV_DIR)\n", "", 1),
         ("-Idrivers/net/wireless/ralink/$(RT_DRV_DIR)/", "-I$(src)/", 2))
    if "RT_DRV_DIR" in makefile.read_text(encoding="utf-8"):
        raise SystemExit("Unexpected paths in the rt3090 Makefile")
    script(PORT / "transplant-band-steering.py", candidate, kernel / WIRELESS / "mt76x2")
    shutil.copytree(candidate, target / "rt3090")


def install(kernel, target):
    script(PORT / "integrate-mi-mini-factory.py", kernel, BUNDLE / "new-files/os/linux/mi_mini_factory.c",
           PORT / "mi-mini-donors/kernel-4.4/mt_wifi_mtd.c")
    edit(kernel / "drivers/net/wireless/wifi_utility/mt_wifi_mtd.c",
         ("/* Isolated MI-MINI Factory adapter, selected only for MT7620. */",
          "/* Checked access to the Factory partition for the RT3883 radios. */", 1),
         ("CONFIG_SOC_MT7620", "CONFIG_SOC_RT3883", 2))
    shutil.copyfile(HERE / "radio.Kconfig", target / "Kconfig")
    (target / "Makefile").write_text("obj-$(CONFIG_RT3883_RADIO)\t+= rt2860v2/\nobj-$(CONFIG_RT3090_AP)\t+= rt3090/\n",
                                     encoding="utf-8", newline="\n")
    for name, line in (("Makefile", "obj-$(CONFIG_RT3883_RADIO) += rt3883/"),
                       ("Kconfig", 'source "drivers/net/wireless/mediatek/rt3883/Kconfig"')):
        path = target.parent / name
        text = path.read_text(encoding="utf-8")
        if text != (PORT / "mi-mini-donors/kernel-4.4" / ("mediatek." + name)).read_text(encoding="utf-8"):
            raise SystemExit("The vendor Wi-Fi directory differs from the pinned reference: " + name)
        path.write_text(text + "\n" + line + "\n", encoding="utf-8", newline="\n")


def stage(tree):
    kernel = tree / "trunk/linux-4.4.x"
    target = kernel / WIRELESS / "rt3883"
    target.mkdir()
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        ethernet(kernel, work)
        switch(kernel)
        radio_5g(kernel, target, work)
        radio_2g(kernel, target, work)
    install(kernel, target)
    dts = kernel_options.DTS + ".dts"
    shutil.copyfile(HERE / "dts" / dts, kernel / "arch/mips/boot/dts/ralink" / dts)
    donor = tree / "trunk/configs/boards/WR1200JS/kernel-4.4.x.config"
    config = kernel / ".config"
    config.write_text(kernel_options.bind(donor.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
    print("PASS: RT3883 kernel sources, device tree and options are staged")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("tree", type=Path)
    stage(parser.parse_args().tree.resolve())
