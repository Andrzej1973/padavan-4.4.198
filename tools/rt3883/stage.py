#!/usr/bin/env python3
"""Give the prepared WR1200JS tree the drivers and board files of the ASUS RT-N56U A1.

    stage.py <padavan tree>

tools/recipient/bind.py calls stage() for boards with "soc": "RT3883". The tree must
be prepared for a Linux 4.4.302 board, and amnezia-source must hold the pinned
Padavan 3.4 sources.
- Ethernet: the LEDE 17.01 frame engine driver.
- Switch: the Padavan 3.4 RTL8367M driver, whose /dev/rtl8367 rc and httpd know.
- 5 GHz: rt2860v2 with the Linux 4.4 port of the Mi Mini, bound to the RT3883.
- 2.4 GHz: the PCI driver of the same vendor code base, built as rt3090_ap.ko.
- Band Steering: both drivers get the prepared WR1200JS code.
- board.h, board.mk and the flash layout of the Padavan 3.4 board profile.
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
import switch

ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "tools/recipient"))
from registry import board

REFERENCE = ROOT / ".internal/firmware/reference/boards/asus-rt-n56u/boards"
PORT = ROOT / ".internal/firmware/overlay/padavan-4.4/candidates/mi-mini"
BUNDLE = PORT / "mi-mini-port-bundle"
DONOR = ROOT / "amnezia-source"
RADIO_5G = "trunk/proprietary/rt_wifi/rtsoc/2.7.X.X/rt2860v2"
RADIO_2G = "trunk/proprietary/rt_wifi/rtpci/2.7.X.X"
WIRELESS = "drivers/net/wireless/mediatek"
DTS = "arch/mips/boot/dts/ralink"
BOARD_MK = """
# The SoC radio serves 5 GHz and a PCIe RT3092 serves 2.4 GHz.
override BOARD_2G_IN_SOC=0
override BOARD_5G_IN_SOC=1
override BOARD_HAS_2G_RADIO=1
override BOARD_HAS_5G_RADIO=1
CFLAGS += -DUSE_WID_2G=3090 -DUSE_WID_5G=3883
# One Ethernet port carries LAN and WAN as VLANs of the RTL8367M switch.
CFLAGS += -DCONFIG_RALINK_RT3883 -DUSE_RTL8367 -DUSE_SINGLE_MAC
"""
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


def board_files(tree, target):
    folder = tree / "trunk/configs/boards" / target["product"]
    folder.mkdir()
    reference = REFERENCE / target["reference"]
    makefile = (reference / "board.mk").read_text(encoding="utf-8")
    header = (reference / "board.h").read_text(encoding="utf-8")
    text = (HERE / "dts" / (target["dts"] + ".dts")).read_text(encoding="utf-8")
    flags = re.findall(r"-D\S+", makefile)
    ports = re.findall(r"^BOARD_NUM_USB_PORTS=(\d+)$", makefile, re.M)
    if target["macro"] != "BOARD_N56U" or flags != ["-DBOARD_N56U", "-DVENDOR_ASUS"] or ports != [str(target["usb_ports"])]:
        raise SystemExit("board.mk differs from the registry")
    if f'"{target["product"]}"' not in header or re.search(r"^#define\s+BOARD_GPIO_PWR_USB", header, re.M):
        raise SystemExit("board.h differs from the registry or adds a USB power pin")
    if f'model = "{target["model"]}";' not in text or f"reg = <0x50000 0x{target['limit']:x}>;" not in text:
        raise SystemExit("The device tree differs from the registry")
    (folder / "board.mk").write_text(makefile.rstrip("\n") + "\n" + BOARD_MK, encoding="utf-8", newline="\n")
    (folder / "board.h").write_text(header, encoding="utf-8", newline="\n")
    shutil.copyfile(REFERENCE / "pt_ralink_8m.config", folder / "partitions.config")
    (tree / "trunk/linux-4.4.x" / DTS / (target["dts"] + ".dts")).write_text(text, encoding="utf-8", newline="\n")
    return folder


def stage(tree, target, donor):
    """Install the hardware half of the board and return its kernel option changes."""
    kernel = tree / "trunk/linux-4.4.x"
    subprocess.run(["git", "-C", str(DONOR), "sparse-checkout", "add", RADIO_5G, RADIO_2G, switch.SOURCE], check=True)
    folder = board_files(tree, target)
    drivers = kernel / WIRELESS / "rt3883"
    drivers.mkdir()
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        ethernet(kernel, work)
        switch.stage(kernel, DONOR, edit)
        radio_5g(kernel, drivers, work)
        radio_2g(kernel, drivers, work)
    install(kernel, drivers)
    before = (tree / f"trunk/configs/boards/{donor}/kernel-4.4.x.config").read_text(encoding="utf-8")
    path = folder / "kernel-4.4.x.config"
    path.write_text(kernel_options.bind(before), encoding="utf-8", newline="\n")
    script(ROOT / ".internal/firmware/overlay/padavan-4.4/scripts/set-nfs-kernel-options.py", ROOT / ".internal/firmware/boards/profiles/wr1200js.config", path)
    old, new = kernel_options.options(before), kernel_options.options(path.read_text(encoding="utf-8"))
    return {key: new.get(key, "n") for key in {**old, **new} if old.get(key, "n") != new.get(key, "n")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("tree", type=Path)
    changes = stage(parser.parse_args().tree.resolve(), board("RT-N56U"), "WR1200JS")
    print(f"PASS: RT3883 kernel sources, device tree and board files are staged; {len(changes)} kernel options differ")
