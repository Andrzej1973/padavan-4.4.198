"""Give the prepared WR1200JS tree the kernel drivers and board files of an MT7620 board.

tools/recipient/bind.py calls this for boards with "soc": "MT7620":
- Ethernet: the LEDE 17.01 frame engine and switch driver, with /dev/mtk_esw for rc;
- 2.4 GHz: rt2860v2 of the pinned Padavan 3.4 tree with the prepared MT7612E
  Band Steering code, built into the kernel. 5 GHz stays the WR1200JS MT7612E module;
- board.h, board.mk and the flash layout of the Padavan 3.4 board profile.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kernel as kernel_options

ROOT = Path(__file__).resolve().parents[2]
PORT = ROOT / ".internal/firmware/overlay/padavan-4.4/candidates/mi-mini"
REFERENCE = ROOT / ".internal/firmware/reference/boards/nilabsent-padavan-ng/trunk/configs/boards"
DONOR_SOURCE = ROOT / "amnezia-source"
RADIO = "trunk/proprietary/rt_wifi/rtsoc/2.7.X.X/rt2860v2"
WIRELESS = "drivers/net/wireless/mediatek"
NAND = "trunk/linux-3.4.x/drivers/mtd/ralink"
BOARD_MK = """
# The SoC radio serves 2.4 GHz. {second_radio}
override BOARD_2G_IN_SOC=1
override BOARD_5G_IN_SOC=0
override BOARD_HAS_2G_RADIO=1
override BOARD_HAS_5G_RADIO={radio_5g}
CFLAGS += -DUSE_WID_2G=7620{wid_5g}
CFLAGS += -DCONFIG_RALINK_MT7620 -DUSE_MTK_ESW -DUSE_SINGLE_MAC -DAP_MODE_LAN_TAGGED
"""


def board_mk(target):
    if target["radio_5g"] == "none":
        text = BOARD_MK.format(second_radio="There is no 5 GHz radio.", radio_5g=0, wid_5g="")
    else:
        text = BOARD_MK.format(second_radio="A PCIe MT7612E serves 5 GHz.", radio_5g=1, wid_5g=" -DUSE_WID_5G=7612")
    # User space sizes its buffers and logs for 128 MB unless the board says otherwise.
    return text + (f"CONFIG_BOARD_RAM_SIZE={target['ram_mb']}\n" if "ram_mb" in target else "")


# The built-in radio also uses these options, but only the Kconfig of the MT7612E driver declares them.
SHARED_RADIO_OPTIONS = """
if MI_MINI_RADIO
config RT_MAX_CLIENTS
	int "Maximum number of Wi-Fi clients"
	default 64
config RT_READ_MAC_FROM_MTD
	bool "Read the radio MAC address from Factory"
	default y
config RT_80211N_DRAFT3
	bool "20/40 MHz coexistence"
endif
"""


def fail(message):
    raise SystemExit("MT7620 staging failed: " + message)


def script(path, *arguments):
    return subprocess.run([sys.executable, "-B", str(path), *map(str, arguments)],
                          check=True, stdout=subprocess.PIPE, text=True).stdout


def ethernet(kernel, work):
    driver = Path(script(PORT / "stage-mimini-lede-ethernet.py", work / "ethernet").splitlines()[-1])
    shutil.copytree(driver, kernel / "drivers/net/ethernet/mediatek", dirs_exist_ok=True)
    path = kernel / "arch/mips/pci/pci-mt7620.c"
    source = path.read_text(encoding="utf-8")
    for resource in ("bridge_base", "pcie_base"):
        source, count = re.subn(rf"if \(!{resource}\)\s+return -ENOMEM;",
                                f"if (IS_ERR({resource}))\n\t\treturn PTR_ERR({resource});", source)
        if count != 1:
            fail("unexpected PCIe mapping check for " + resource)
    path.write_text(source, encoding="utf-8", newline="\n")
    script(ROOT / "tools/mt7620/prepare-button.py", kernel)
    script(ROOT / "tools/mt7620/prepare-switch.py", kernel)


def radio(kernel, work):
    subprocess.run(["git", "-C", str(DONOR_SOURCE), "sparse-checkout", "add", RADIO], check=True)
    candidate = work / "rt2860v2"
    shutil.copytree(DONOR_SOURCE / RADIO, candidate, symlinks=True)
    bundle = PORT / "mi-mini-port-bundle"
    manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
    patch = bundle / "radio-source.diff"
    if hashlib.sha256(patch.read_bytes()).hexdigest() != manifest["patch_sha256"]:
        fail("the 2.4 GHz driver patch differs from its manifest")
    # Outside any repository, git apply works on the current directory.
    subprocess.run(["git", "apply", str(patch)], cwd=candidate, check=True,
                   env={**os.environ, "GIT_CEILING_DIRECTORIES": str(work)})
    for name, digest in manifest["new_file_sha256"].items():
        source = bundle / "new-files" / name
        if hashlib.sha256(source.read_bytes()).hexdigest() != digest:
            fail("a 2.4 GHz driver file differs from its manifest: " + name)
        (candidate / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, candidate / name)
    script(PORT / "prepare-rbus-checked-stop.py", candidate)
    script(PORT / "transplant-band-steering.py", candidate, kernel / WIRELESS / "mt76x2")
    script(PORT / "install-mi-mini-radio-candidate.py", kernel, candidate)


def nand(kernel, work):
    """The Padavan 3.4 NAND driver with its device-tree probe for Linux 4.4."""
    subprocess.run(["git", "-C", str(DONOR_SOURCE), "sparse-checkout", "add", NAND], check=True)
    candidate = work / "nand"
    candidate.mkdir()
    for name in ("ralink_nand.c", "ralink_nand.h"):
        shutil.copyfile(DONOR_SOURCE / NAND / name, candidate / name)
    subprocess.run(["git", "apply", str(ROOT / "tools/mt7620/nand/ralink-nand-linux-4.4.patch")], cwd=candidate, check=True,
                   env={**os.environ, "GIT_CEILING_DIRECTORIES": str(work)})
    script(ROOT / "tools/mt7620/nand/check-nand.py", candidate)
    maps = kernel / "drivers/mtd/maps"
    shutil.copytree(candidate, maps, dirs_exist_ok=True)
    with (maps / "Makefile").open("a", encoding="utf-8", newline="\n") as makefile:
        makefile.write("obj-$(CONFIG_MTD_NAND_RALINK)\t+= ralink_nand.o\n")
    path = maps / "Kconfig"
    source = path.read_text(encoding="utf-8")
    if not source.endswith("\nendmenu\n"):
        fail("unexpected end of the MTD maps menu")
    path.write_text(source[:-len("endmenu\n")] + """config MTD_NAND_RALINK
	bool "NAND controller of the MT7620"
	depends on SOC_MT7620 && OF

endmenu
""", encoding="utf-8", newline="\n")


def board_files(tree, target):
    folder = tree / "trunk/configs/boards" / target["product"]
    if folder.exists():
        fail("the SDK already contains " + target["product"])
    folder.mkdir()
    reference = REFERENCE / target["reference"]
    makefile = (reference / "board.mk").read_text(encoding="utf-8")
    if len(re.findall(rf"^CFLAGS \+=(?: -D\w+)*? -D{target['macro']}(?= |$)", makefile, re.M)) != 1:
        fail("board.mk does not define " + target["macro"])
    if re.search(r"USE_MTK_ESW|USE_WID_|CONFIG_RALINK_MT7620|BOARD_HAS_2G_RADIO", makefile):
        fail("board.mk already selects the radios or the switch")
    ports = re.findall(r"^BOARD_NUM_USB_PORTS=(\d+)$", makefile, re.M)
    if ports != [str(target["usb_ports"])]:
        fail("board.mk USB ports differ from the registry")
    (folder / "board.mk").write_text(makefile.rstrip("\n") + "\n" + board_mk(target), encoding="utf-8", newline="\n")
    header = (reference / "board.h").read_text(encoding="utf-8")
    if f'"{target["product"]}"' not in header:
        fail("board.h product ID differs from the registry")
    (folder / "board.h").write_text(header, encoding="utf-8", newline="\n")
    shutil.copyfile(REFERENCE / target.get("partitions", "pt_ralink_16m.config"), folder / "partitions.config")

    destination = tree / "trunk/linux-4.4.x/arch/mips/boot/dts/ralink"
    source = ROOT / "tools/mt7620/dts"
    for name in ("mt7620a-padavan.dtsi", target["dts"] + ".dts"):
        shutil.copyfile(source / name, destination / name)
    text = (source / (target["dts"] + ".dts")).read_text(encoding="utf-8")
    if f'model = "{target["model"]}";' not in text:
        fail("device tree model differs from the registry")
    if f"padavan,ports = <{' '.join(map(str, target['ports']))}>;" not in text:
        fail("device tree sockets differ from the registry")
    # Padavan 3.4 switched the USB power pin in rc; the 4.4 SDK leaves it to the device tree.
    for pin in map(int, re.findall(r"^#define\s+BOARD_GPIO_PWR_USB2?\s+(\d+)", header, re.M)):
        bank, first = next((bank, first) for bank, first in ((3, 72), (2, 40), (1, 24), (0, 0)) if pin >= first)
        if f"gpio = <&gpio{bank} {pin - first} 0>;\n\t\tenable-active-high;" not in text:
            fail(f"the device tree does not switch USB power on GPIO {pin}")
    return folder


def stage(tree, target, donor):
    """Install the hardware half of the board and return its kernel option changes."""
    kernel = tree / "trunk/linux-4.4.x"
    folder = board_files(tree, target)
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        ethernet(kernel, work)
        radio(kernel, work)
        if target["radio_5g"] == "none":
            with (kernel / WIRELESS / "mi-mini/Kconfig").open("a", encoding="utf-8", newline="\n") as options:
                options.write(SHARED_RADIO_OPTIONS)
            # The PCI helper of the vendor drivers does not compile without PCI, as on MT7628.
            makefile = kernel / "drivers/net/wireless/wifi_utility/Makefile"
            source = makefile.read_text(encoding="utf-8")
            objects = "wifi_utility-objs := mt_wifi_mtd.o pci_mediatek_rbus.o"
            if source.count(objects) != 1:
                fail("unexpected wifi_utility objects")
            makefile.write_text(source.replace(
                objects, "wifi_utility-y := mt_wifi_mtd.o\nwifi_utility-$(CONFIG_PCI) += pci_mediatek_rbus.o"),
                encoding="utf-8", newline="\n")
        if target["nand"]:
            nand(kernel, work)
    before = (tree / f"trunk/configs/boards/{donor}/kernel-4.4.x.config").read_text(encoding="utf-8")
    after = kernel_options.bind(before, target)
    path = folder / "kernel-4.4.x.config"
    path.write_text(after, encoding="utf-8", newline="\n")
    script(ROOT / ".internal/firmware/overlay/padavan-4.4/scripts/set-nfs-kernel-options.py", ROOT / ".internal/firmware/boards/profiles/wr1200js.config", path)
    old, new = kernel_options.options(before), kernel_options.options(path.read_text(encoding="utf-8"))
    return {key: new.get(key, "n") for key in {**old, **new} if old.get(key, "n") != new.get(key, "n")}
