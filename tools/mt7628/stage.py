"""Give the prepared WR1200JS tree the kernel drivers and board files of an MT7628 board.

tools/recipient/bind.py calls this for boards with "soc": "MT7628":
- Ethernet: the LEDE 17.01 frame engine and RT3050 switch driver, with /dev/mtk_esw for rc;
- 2.4 GHz: the MediaTek MT7628 driver of a pinned Padavan 4.4 tree, as a module;
- board.h and board.mk of the Padavan 3.4 board profile; the device tree has the flash layout.
"""
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kernel as kernel_options

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PORT = ROOT / ".internal/firmware/overlay/padavan-4.4/candidates/mi-mini"
REFERENCE = ROOT / ".internal/firmware/reference/boards/nilabsent-padavan-ng/trunk/configs/boards"
WIRELESS = "drivers/net/wireless/mediatek"
# See docs/MI-4C-PORT.md for the origin of the driver and the decision to use it.
RADIO_ORIGIN = "https://github.com/Plumbum-13/padavan-4.4-tplink.git"
RADIO_COMMIT = "d2e524049fa4c41f5c445d17eefc1d27ce65c6a1"
RADIO_TREES = {"mt7628": "f16a2bbf38ce52544b6535b417c50f7c4e820f58",
               "mt7628_ap": "370de59ffbe9519c604efc0647d8e314705c51c9"}
RADIO_SOURCE = ROOT / "mt7628-source"
BOARD_MK = """
# The radio of the SoC serves 2.4 GHz; there is no other one.
override BOARD_2G_IN_SOC=1
override BOARD_5G_IN_SOC=0
override BOARD_HAS_2G_RADIO=1
override BOARD_HAS_5G_RADIO=0
CONFIG_BOARD_RAM_SIZE:=64
CFLAGS += -DCONFIG_RALINK_MT7628 -DUSE_MTK_ESW -DUSE_SINGLE_MAC -DAP_MODE_LAN_TAGGED
# The switch counts frames, not bytes.
CFLAGS += -DRSTATS_SKIP_ESW
"""


def fail(message):
    raise SystemExit("MT7628 staging failed: " + message)


def script(path, *arguments):
    return subprocess.run([sys.executable, "-B", str(path), *map(str, arguments)],
                          check=True, stdout=subprocess.PIPE, text=True).stdout


def edit(path, *changes):
    """Replace each fragment, which must occur exactly once."""
    source = path.read_text(encoding="utf-8")
    for before, after in changes:
        if source.count(before) != 1:
            fail(f"expected one {before[:60]!r} in {path.name}, found {source.count(before)}")
        source = source.replace(before, after)
    path.write_text(source, encoding="utf-8", newline="\n")


def ethernet(kernel, work):
    driver = Path(script(PORT / "stage-mimini-lede-ethernet.py", work / "ethernet").splitlines()[-1])
    shutil.copytree(driver, kernel / "drivers/net/ethernet/mediatek", dirs_exist_ok=True)
    script(HERE / "prepare-switch.py", kernel)


def fetch_radio():
    """Check out only the driver, and compare it with the reviewed Git trees."""
    def git(*arguments, retry=False):
        command = ["git", "-C", str(RADIO_SOURCE), *arguments]
        if retry:
            command = [sys.executable, "-B", str(ROOT / "tools/retry-source-command.py"), *command]
        return subprocess.run(command, check=True, stdout=None if retry else subprocess.PIPE, text=True).stdout

    folder = f"trunk/linux-4.4.x/{WIRELESS}"
    if not RADIO_SOURCE.exists():
        RADIO_SOURCE.mkdir()
        git("init", "-q")
        git("remote", "add", "origin", RADIO_ORIGIN)
        git("config", "remote.origin.promisor", "true")
        git("config", "remote.origin.partialclonefilter", "blob:none")
        git("sparse-checkout", "init", "--cone")
        git("sparse-checkout", "set", *(f"{folder}/{name}" for name in RADIO_TREES))
        git("fetch", "--filter=blob:none", "--depth=1", "origin", RADIO_COMMIT, retry=True)
        git("checkout", "--detach", RADIO_COMMIT, retry=True)
    if git("rev-parse", "HEAD").strip() != RADIO_COMMIT:
        fail("the radio driver checkout is at another commit")
    for name, digest in RADIO_TREES.items():
        if git("rev-parse", f"HEAD:{folder}/{name}").strip() != digest:
            fail(f"the driver folder {name} differs from the reviewed one")
    if git("status", "--porcelain").strip():
        fail("the radio driver checkout has local changes")
    return RADIO_SOURCE / folder


def radio(kernel):
    source, parent = fetch_radio(), kernel / WIRELESS
    for name in RADIO_TREES:
        if any(path.is_symlink() for path in (source / name).rglob("*")):
            fail("symbolic links in the radio driver")
        shutil.copytree(source / name, parent / name)
    with (parent / "mt7628_ap/Kconfig").open("a", encoding="utf-8", newline="\n") as stream:
        stream.write((HERE / "radio.Kconfig").read_text(encoding="utf-8"))
    edit(parent / "Kconfig",
         ('\tconfig FIRST_IF_MT7915\n', '\tconfig FIRST_IF_MT7628\n\tbool "MT7628"\n\tdepends on SOC_MT7620\n\n'
                                        '\tconfig FIRST_IF_MT7915\n'),
         ("\tdefault 7626 if FIRST_IF_MT7626\n", "\tdefault 7626 if FIRST_IF_MT7626\n\tdefault 7628 if FIRST_IF_MT7628\n"),
         ("if (FIRST_IF_MT7615E || SECOND_IF_MT7615E || FIRST_IF_MT7915)\n",
          'if (FIRST_IF_MT7628)\nmenu "MediaTek MT7628 Wireless driver"\n'
          f'source "{WIRELESS}/mt7628_ap/Kconfig"\nendmenu\nendif\n\n'
          "if (FIRST_IF_MT7615E || SECOND_IF_MT7615E || FIRST_IF_MT7915)\n"))
    with (parent / "Makefile").open("a", encoding="utf-8", newline="\n") as stream:
        stream.write("obj-$(CONFIG_MT7628_AP) += mt7628_ap/\n")
    # The PCI helper of the older drivers does not build without PCI.
    edit(kernel / "drivers/net/wireless/wifi_utility/Makefile",
         ("wifi_utility-objs := mt_wifi_mtd.o pci_mediatek_rbus.o",
          "wifi_utility-y := mt_wifi_mtd.o\nwifi_utility-$(CONFIG_PCI) += pci_mediatek_rbus.o"))


def board_files(tree, target):
    folder = tree / "trunk/configs/boards" / target["product"]
    if folder.exists():
        fail("the SDK already contains " + target["product"])
    folder.mkdir()
    reference = REFERENCE / target["reference"]
    makefile = (reference / "board.mk").read_text(encoding="utf-8")
    if len(re.findall(rf"^CFLAGS \+= -D{target['macro']}$", makefile, re.M)) != 1:
        fail("board.mk does not define " + target["macro"])
    if re.search(r"USE_MTK_ESW|USE_WID_|CONFIG_RALINK_MT7628|BOARD_HAS_2G_RADIO", makefile):
        fail("board.mk already selects the radio or the switch")
    ports = re.findall(r"^BOARD_NUM_USB_PORTS=(\d+)$", makefile, re.M)
    if ports != [str(target["usb_ports"])]:
        fail("board.mk USB ports differ from the registry")
    (folder / "board.mk").write_text(makefile.rstrip("\n") + "\n" + BOARD_MK, encoding="utf-8", newline="\n")
    header = (reference / "board.h").read_text(encoding="utf-8")
    if f'"{target["product"]}"' not in header:
        fail("board.h product ID differs from the registry")
    # Padavan 3.4 shows every PHY of the SoC; the pages here show the sockets.
    header, count = re.subn(r"(?m)^(#define BOARD_NUM_ETH_EPHY\s+)\d+$", rf"\g<1>{len(target['ports'])}", header)
    if count != 1:
        fail("board.h does not give the number of Ethernet sockets")
    (folder / "board.h").write_text(header, encoding="utf-8", newline="\n")

    destination = tree / "trunk/linux-4.4.x/arch/mips/boot/dts/ralink"
    for name in ("mt7628an-padavan.dtsi", target["dts"] + ".dts"):
        shutil.copyfile(HERE / "dts" / name, destination / name)
    text = (HERE / "dts" / (target["dts"] + ".dts")).read_text(encoding="utf-8")
    if f'model = "{target["model"]}";' not in text:
        fail("device tree model differs from the registry")
    if f"padavan,ports = <{' '.join(map(str, target['ports']))}>;" not in text:
        fail("device tree sockets differ from the registry")
    if not re.search(rf'label = "firmware";\s+reg = <0x[0-9a-f]+ {target["firmware_limit"]}>;', text):
        fail("device tree firmware area differs from the registry")
    return folder


def stage(tree, target, donor):
    """Install the hardware half of the board and return its kernel option changes."""
    kernel = tree / "trunk/linux-4.4.x"
    folder = board_files(tree, target)
    with tempfile.TemporaryDirectory() as temporary:
        ethernet(kernel, Path(temporary))
    radio(kernel)
    # The SDK selects a built-in device tree only for MT7621.
    edit(kernel / "arch/mips/ralink/Kconfig",
         ("\tconfig SOC_MT7620\n", "\tconfig SOC_MT7620\n\t\tselect BUILTIN_DTB\n"))
    before = (tree / f"trunk/configs/boards/{donor}/kernel-4.4.x.config").read_text(encoding="utf-8")
    path = folder / "kernel-4.4.x.config"
    path.write_text(kernel_options.bind(before, target), encoding="utf-8", newline="\n")
    script(ROOT / ".internal/firmware/overlay/padavan-4.4/scripts/set-nfs-kernel-options.py", ROOT / ".internal/firmware/boards/profiles/wr1200js.config", path)
    old, new = kernel_options.options(before), kernel_options.options(path.read_text(encoding="utf-8"))
    return {key: new.get(key, "n") for key in {**old, **new} if old.get(key, "n") != new.get(key, "n")}
