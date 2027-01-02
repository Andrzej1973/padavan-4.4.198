#!/usr/bin/env python3
"""Bind a tree prepared by the WR1200JS recipe to another board.

Hardware facts come from the board's own SDK or overlay files. Service changes
come from the prepared WR1200JS tree: kernel options are transferred as the
difference that the recipe made to the WR1200JS board configuration.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from registry import ROOT, board

# Boards with another SoC family: kernel half in stage.py, services in prepare-user.py.
FAMILIES = {"MT7620": ROOT / "tools/mt7620", "MT7628": ROOT / "tools/mt7628", "RT3883": ROOT / "tools/rt3883"}

DONOR = "WR1200JS"
OPTION = re.compile(r"^(?:# )?(CONFIG_[A-Za-z0-9_]+)(?:=(.*)| is not set)$")
# Hardware selections of the donor board stay with the donor.
DONOR_HARDWARE = re.compile(r"CONFIG_(USB(?!IP)|PHY_MTK_TPHY|SCSI|BLK_DEV_SD|RALINK_BUILTIN_DTB_NAME)")
# Boards without a USB port have no use for these.
USB_ONLY = re.compile(r"CONFIG_(USB|EXT[34]_|JBD2|FS_MBCACHE|FUSE_FS|CUSE|V?FAT_|EXFAT_)")
# Board wiring that the donor does not have to share.
BOARD_WIRING = ("CONFIG_MTD", "CONFIG_SPI", "CONFIG_RAETH", "CONFIG_GE", "CONFIG_REGMAP", "CONFIG_LEDS", "CONFIG_GPIO")
# Options of the donor's MT7612E driver; a board with another 5 GHz radio has its own.
# RT_80211N_DRAFT3 is 20/40 MHz coexistence: the MT7610 driver scans for it only on
# channels 1-14, and MT7610E serves 5 GHz only.
DONOR_RADIO = ("CONFIG_MT76X2_", "CONFIG_RT_SECOND_IF_MT7612E", "CONFIG_RT_SECOND_CARD",
               "CONFIG_RT_DOT11R_FT", "CONFIG_RT_DOT11K_RRM", "CONFIG_RT_80211N_DRAFT3")
# One MT7615D serves both bands with its own driver, so nothing of the MT7603E stays either.
DBDC_RADIO = "MT7615D"
DONOR_DBDC = ("CONFIG_FIRST_IF_", "CONFIG_RT_FIRST_CARD", "CONFIG_RT_SECOND_IF_", "CONFIG_MT7603E_", "CONFIG_MT76X3_",
              "CONFIG_RT_BAND_STEERING", "CONFIG_RT_MAX_CLIENTS", "CONFIG_RT_READ_MAC_FROM_MTD")
# The SDK turns these on and off from the firmware profile.
PROFILE_OPTIONS = {"CONFIG_NET_SCH_CAKE", "CONFIG_SHORTCUT_FE", "CONFIG_WIREGUARD"}
# Dictionary key of the shared footer credit; the image check reads it by name.
SHARED_NAME = "WR1200JS_Credit"
# The image check compares this script with the reviewed copy; it names the donor only in a comment.
SHARED_FILES = {"trunk/user/sqm-qos/scripts/run.sh"}
BOARD_FILES = ("board.h", "board.mk", "kernel-4.4.x.config")
SWITCH_ANCHOR = re.compile(r"#if defined\(BOARD_MIR3Gv2\)\n\t/\* Only WAN, LAN1 and LAN2 are wired on this board\. \*/\n"
                           r".*?#endif\n", re.S)
STATUS_ANCHOR = re.compile(r"#if defined\(BOARD_MIR3Gv2\)\n\t\tif \(physical >= 2\) port = 4 - \(int\)physical;\n"
                           r".*?#endif\n", re.S)


def fail(message):
    raise SystemExit("Recipient binding failed: " + message)


def donor_only(key, target):
    """Donor hardware that this board does not have to share."""
    return (bool(DONOR_HARDWARE.match(key)) or (not target["usb_ports"] and bool(USB_ONLY.match(key)))
            or (target["radio_5g"] != "MT7612E" and key.startswith(DONOR_RADIO))
            or (target["radio_5g"] == DBDC_RADIO and key.startswith(DONOR_DBDC)))


def git(tree, *arguments):
    return subprocess.run(["git", "-C", str(tree), *arguments], check=True, capture_output=True).stdout


def options(text):
    return {match[1]: match[2] if match[2] is not None else "n"
            for match in map(OPTION.match, text.splitlines()) if match}


def set_options(text, values):
    lines, pending = [], dict(values)
    for line in text.splitlines():
        match = OPTION.match(line)
        if match and match[1] in values:
            if match[1] not in pending:
                continue
            value = pending.pop(match[1])
            line = f"# {match[1]} is not set" if value == "n" else f"{match[1]}={value}"
        lines.append(line)
    lines += [f"# {key} is not set" if value == "n" else f"{key}={value}" for key, value in pending.items()]
    return "\n".join(lines) + "\n"


def stage_board(tree, target):
    """Install the board directory and device tree next to the donor's."""
    boards = tree / "trunk/configs/boards"
    folder = boards / target["product"]
    if target.get("stage"):
        subprocess.run([sys.executable, str(ROOT / target["stage"]), str(tree)], check=True)
        # The stage script also writes the pre-recipe service configuration.
        (tree / "trunk/.config").unlink()
    elif target["source"] == "overlay":
        overlay = ROOT / ".internal/firmware/overlay/padavan-4.4/trunk"
        if folder.exists():
            fail("the SDK already contains " + target["product"])
        folder.mkdir()
        for name in BOARD_FILES:
            shutil.copyfile(overlay / "configs/boards" / target["product"] / name, folder / name)
        name = Path("linux-4.4.x/arch/mips/boot/dts/ralink") / (target["dts"] + ".dts")
        shutil.copyfile(overlay / name, tree / "trunk" / name)
    profile = folder / "l1profile.dat"
    if not profile.exists():
        shutil.copyfile(boards / DONOR / "l1profile.dat", profile)
    for name in (*BOARD_FILES, "l1profile.dat"):
        if not (folder / name).is_file():
            fail(f"missing board file {folder / name}")
    makefile = (folder / "board.mk").read_text(encoding="utf-8")
    if not re.search(r"(?<!\S)-D" + target["macro"] + r"(?!\S)", makefile):
        fail("board.mk does not define " + target["macro"])
    ports = re.findall(r"^BOARD_NUM_USB_PORTS=(\d+)$", makefile, re.M)
    if [int(port) for port in ports] != [target["usb_ports"]]:
        fail("board.mk USB ports differ from the registry")
    header = (folder / "board.h").read_text(encoding="utf-8")
    if f'"{target["product"]}"' not in header:
        fail("board.h product ID differs from the registry")
    device_tree = tree / "trunk/linux-4.4.x/arch/mips/boot/dts/ralink" / (target["dts"] + ".dts")
    source = device_tree.read_text(encoding="utf-8")
    if f'model = "{target["model"]}";' not in source:
        fail("device tree model differs from the registry")
    if target["usb_ports"] and not all(
            re.search(r"^&" + node + r" \{[^}]*status = \"okay\";", source, re.M) for node in ("xhci", "u3phy1")):
        fail("the device tree leaves the MT7621 USB host disabled")
    # Padavan 3.4 switched the USB power pin in rc; the 4.4 SDK leaves it to the device tree.
    for pin in map(int, re.findall(r"^#define\s+BOARD_GPIO_PWR_USB2?\s+(\d+)", header, re.M)):
        if not re.search(rf"\bgpios? = <&gpio{pin // 32} {pin % 32} GPIO_ACTIVE_HIGH>", source):
            fail(f"the device tree does not switch USB power on GPIO {pin}")
    if target["product"] == "RT-N56UB1":
        ralink = tree / "trunk/user/rc/ralink.c"
        code = ralink.read_text(encoding="utf-8")
        anchor = "get_wired_mac_e2p_offset(int is_wan)\n{\n#if "
        if code.count(anchor) != 1:
            fail("unexpected SDK wired MAC selector")
        replacement = anchor[:-4] + (
            "#if defined (BOARD_N56UB1)\n"
            "\treturn is_wan ? 0x0004 : 0x8004;\n#elif "
        )
        ralink.write_text(code.replace(anchor, replacement), encoding="utf-8")
    if target["product"] == "NEWIFI":
        # The SDK gives LAN the WAN address. The LAN address is at 0xe000
        # (OpenWrt mt7621_lenovo_newifi-d1.dts), the default offset of MT7621.
        ralink = tree / "trunk/user/rc/ralink.c"
        code = ralink.read_text(encoding="utf-8")
        anchor = "#elif defined (BOARD_RM2100) || defined (BOARD_NEWIFI) \n\treturn 0xe006;"
        if code.count(anchor) != 1:
            fail("unexpected SDK wired MAC selector")
        ralink.write_text(code.replace(anchor, anchor.replace(" || defined (BOARD_NEWIFI) ", "")), encoding="utf-8")
    return folder


def bind_kernel(tree, target, folder):
    relative = f"trunk/configs/boards/{DONOR}/kernel-4.4.x.config"
    before = options(git(tree, "show", "HEAD:" + relative).decode())
    after = options((tree / relative).read_text(encoding="utf-8"))
    changes = {key: after.get(key, "n") for key in {**before, **after}
               if before.get(key, "n") != after.get(key, "n") and not donor_only(key, target)}
    path = folder / "kernel-4.4.x.config"
    original = path.read_text(encoding="utf-8")
    current = options(original)
    if current.get("CONFIG_RALINK_BUILTIN_DTB_NAME") != f'"{target["dts"]}"':
        fail("kernel device tree selection differs from the registry")
    # Overlay configurations can lack service options that WR1200JS inherits from the SDK.
    # The shared SDK configuration policy selects GRE independently of PPTP.
    inherited = {key: value for key, value in after.items()
                 if value in ("y", "m") and current.get(key, "n") == "n" and key not in PROFILE_OPTIONS
                 and not donor_only(key, target) and not key.startswith(BOARD_WIRING)}
    values = {**inherited, **changes, **target.get("kernel", {})}
    # FULLCONENAT consumes the conntrack event notifier.
    if current.get("CONFIG_NETFILTER_XT_TARGET_FULLCONENAT") in ("y", "m"):
        values["CONFIG_NF_CONNTRACK_EVENTS"] = "y"
    if not target["usb_ports"]:
        values.update({"CONFIG_USB": "n", "CONFIG_BLK_DEV_SD": "n"})
    path.write_text(set_options(original, values), encoding="utf-8", newline="\n")
    subprocess.run([sys.executable, str(ROOT / ".internal/firmware/overlay/padavan-4.4/scripts/set-nfs-kernel-options.py"),
                    str(ROOT / ".internal/firmware/boards/profiles/wr1200js.config"), str(path)], check=True)
    final = options(path.read_text(encoding="utf-8"))
    if target["radio_5g"] == DBDC_RADIO:
        radio = {"CONFIG_FIRST_IF_MT7615E": "y", "CONFIG_SECOND_IF_NONE": "y", "CONFIG_DBDC_MODE": "y",
                 "CONFIG_MT7615_AP": "m", "CONFIG_FIRST_IF_MT7603E": "n", "CONFIG_RT_SECOND_IF_MT7612E": "n"}
    else:
        radio = {"CONFIG_FIRST_IF_MT7603E": "y", "CONFIG_RT_SECOND_IF_" + target["radio_5g"]: "y",
                 "CONFIG_RT_SECOND_IF_RF_OFFSET": "0x8000",
                 "CONFIG_MT7603E_BAND_STEERING_7603": "y", "CONFIG_RT_BAND_STEERING": "y"}
    for key, value in {**radio, "CONFIG_RT_FIRST_IF_RF_OFFSET": "0x0",
                       "CONFIG_MTD_NAND_MTK": "y" if target["nand"] else "n",
                       "CONFIG_SOC_MT7621": "y"}.items():
        if final.get(key, "n") != value:
            fail(f"{key} is {final.get(key, 'n')}, expected {value}")
    ports = [int(final["CONFIG_RAETH_ESW_PORT_" + name]) for name in ("WAN", "LAN1", "LAN2", "LAN3", "LAN4")]
    if ports[:len(target["ports"])] != target["ports"]:
        fail(f"switch ports {ports} differ from the registry {target['ports']}")
    return values


def bind_firmware_config(tree, target):
    template = tree / "trunk/configs/templates" / (DONOR + ".config")
    text = template.read_text(encoding="utf-8")
    values = {"CONFIG_FIRMWARE_PRODUCT_ID": f'"{target["product"]}"', **target.get("firmware", {})}
    if text.splitlines().count(f'CONFIG_FIRMWARE_PRODUCT_ID="{DONOR}"') != 1:
        fail("the prepared WR1200JS template lost its product ID")
    if target["soc"] in FAMILIES:
        values.update({"CONFIG_PRODUCT": target["soc"], "CONFIG_FIRMWARE_MT7621_OC": "n"})
    # Shared donor preparation can require this selector even when the recipient
    # excludes the service. Restore the recipient policy before compiling rc.
    if "WR_BAND_STEERING" in target["excluded"]:
        values["CONFIG_FIRMWARE_INCLUDE_WR_BAND_STEERING"] = "n"
    text = set_options(text, values)
    requested = options((ROOT / ".internal/firmware/boards/profiles/wr1200js.config").read_text(encoding="utf-8"))
    for name in ("CONFIG_FIRMWARE_ENABLE_USB", "CONFIG_FIRMWARE_INCLUDE_SQM"):
        # USB-less and IoT tools read an explicit selector.
        text = re.sub(rf"^(?:# {name} is not set|{name}=.*)$", f"{name}={requested[name]}", text, flags=re.M)
    if (options(text)["CONFIG_FIRMWARE_ENABLE_USB"] == "y") != bool(target["usb_ports"]):
        fail("the service configuration and the board disagree about USB")
    (tree / "trunk/configs/templates" / (target["product"] + ".config")).write_text(
        text, encoding="utf-8", newline="\n")


def rebind_identity(tree, target):
    """Replace the donor macro and product ID in every prepared source file."""
    names = set(git(tree, "grep", "-lz", "--untracked", "--no-exclude-standard", DONOR, "--", "trunk").decode().split("\0")) - {""}
    changed = []
    for name in sorted(names):
        if name in SHARED_FILES or name.startswith(
                (f"trunk/configs/boards/{DONOR}/", f"trunk/configs/templates/{DONOR}.config")):
            continue
        path = tree / name
        data = path.read_bytes()
        if path.is_symlink() or b"\0" in data:
            continue
        text = data.decode("utf-8", "surrogateescape")
        text = text.replace("BOARD_" + DONOR, target["macro"])
        text = re.sub(rf"(?<![A-Za-z0-9_]){DONOR}(?![A-Za-z0-9_])", target["product"], text)
        if DONOR in text.replace(SHARED_NAME, ""):
            fail(f"{name} keeps a {DONOR} identifier")
        path.write_bytes(text.encode("utf-8", "surrogateescape"))
        changed.append(name)
    return changed


def bind_ports(tree, target):
    """Map the logical WAN and LAN sockets to this board's switch PHYs."""
    table = ", ".join(map(str, target["ports"]))
    switch = tree / "trunk/user/rc/switch_mtk_esw.c"
    web = tree / "trunk/user/httpd/web_ex.c"
    for path, anchor, code in (
        (switch, SWITCH_ANCHOR,
         f"\t/* {target['title']}: PHYs of WAN, LAN1 and the following sockets. */\n"
         f"\tstatic const unsigned char socket_phy[] = {{ {table} }};\n"
         "\tport_x = socket_phy[port_x < sizeof(socket_phy) ? port_x : 0];\n"),
        (web, STATUS_ANCHOR,
         f"\t\tstatic const unsigned char socket_phy[] = {{ {table} }};\n"
         "\t\tunsigned int socket;\n"
         "\t\tfor (socket = 0; socket < sizeof(socket_phy); socket++)\n"
         "\t\t\tif (socket_phy[socket] == physical) port = (int)socket;\n"),
    ):
        text, count = anchor.subn(lambda _: code, path.read_text(encoding="utf-8"))
        if count != 1:
            fail(f"WAN socket mapping changed in {path.name}")
        path.write_text(text, encoding="utf-8", newline="\n")
    page = tree / "trunk/user/www/n56u_ribbon_fixed/Advanced_WAN_Content.asp"
    text = page.read_text(encoding="utf-8")
    old = "(wr_wan_product == 'MI-R3Gv2' ? 2 : Math.min(4, support_num_ephy() - 1))"
    if text.count(old) != 1 or f"wr_wan_product == '{target['product']}'" not in text:
        fail("WAN socket page mapping changed")
    page.write_text(text.replace(old, str(len(target["ports"]) - 1)), encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tree", type=Path)
    parser.add_argument("--board", required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    target, tree = board(args.board), args.tree.resolve()
    receipt = tree / "band-steering-source-integration.json"
    steering = json.loads(receipt.read_text(encoding="utf-8"))
    if steering.get("product") != DONOR or steering.get("preparation_complete") is not True:
        fail("complete WR1200JS Band Steering preparation required")
    family = FAMILIES.get(target["soc"])
    if family:
        sys.path.insert(0, str(family))
        import stage
        kernel = stage.stage(tree, target, DONOR)
    else:
        kernel = bind_kernel(tree, target, stage_board(tree, target))
    bind_firmware_config(tree, target)
    changed = rebind_identity(tree, target)
    bind_ports(tree, target)
    if family:
        subprocess.run([sys.executable, "-B", str(family / "prepare-user.py"), str(tree), target["product"]], check=True)
    subprocess.run([sys.executable, "-B", str(ROOT / "tools/recipient/check-mac.py"), str(tree),
                    "--board", target["product"]], check=True)
    subprocess.run([sys.executable, "-B", str(ROOT / "tools/prepare-firmware-recovery-note.py"), str(tree),
                    "--board", target["product"]], check=True)
    steering.update(product=target["product"], prepared_from=DONOR)
    receipt.write_text(json.dumps(steering, indent=2) + "\n", encoding="utf-8")
    args.report.write_text(json.dumps({
        "board": target["product"], "macro": target["macro"], "ports": target["ports"],
        "kernel_options": dict(sorted(kernel.items())), "rebound_files": changed,
        "evidence": target["evidence"], "hardware_tested": False}, indent=2) + "\n", encoding="utf-8")
    print(f"PASS: {target['title']} bound to the WR1200JS recipe: "
          f"{len(kernel)} kernel options, {len(changed)} source files")


if __name__ == "__main__":
    main()
