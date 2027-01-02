#!/usr/bin/env python3
"""Check where a bound tree reads the wired MAC addresses of its board.

    check-mac.py <sdk> --board PRODUCT

- LAN and WAN must have different addresses. rc derives the WAN address when the
  board stores only one.
- The MT7620 Ethernet driver does not start without a valid address in Factory,
  so its device tree has to name the offset that rc uses.
"""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from registry import board


def fail(message):
    raise SystemExit("Wired MAC check failed: " + message)


def function(source, name):
    match = re.search(r"^inline int\n" + name + r"\([^)]*\)\n\{\n.*?^\}\n", source, re.M | re.S)
    if not match:
        fail(f"rc has no {name}")
    return match[0].replace("inline int", "static int", 1)


def rc_offsets(tree, target):
    """Compile the two selectors of rc for this board and run them."""
    rc = (tree / "trunk/user/rc/ralink.c").read_text(encoding="utf-8", errors="surrogateescape")
    header = (tree / "trunk/user/shared/include/ralink_priv.h").read_text(encoding="utf-8", errors="surrogateescape")
    block = re.search(r"^#if defined \(BOARD_WE410443_TC\)\n(?:.*\n)*?#endif\n", header, re.M)
    if not block or "OFFSET_MAC_GMAC2" not in block[0]:
        fail("the MAC offsets of ralink_priv.h changed")
    program = ("#include <stdio.h>\n" + block[0] + function(rc, "get_wired_mac_is_single")
               + function(rc, "get_wired_mac_e2p_offset")
               + 'int main(void) { printf("%d %d %d", get_wired_mac_is_single(), '
                 "get_wired_mac_e2p_offset(0), get_wired_mac_e2p_offset(1)); return 0; }\n")
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder, "mac.c")
        source.write_text(program, encoding="utf-8")
        subprocess.run(["gcc", f"-D{target['macro']}", f"-DCONFIG_RALINK_{target['soc']}",
                        str(source), "-o", folder + "/mac"], check=True)
        return map(int, subprocess.run([folder + "/mac"], check=True, capture_output=True, text=True).stdout.split())


def tree_offset(tree, target):
    """The offset in the device tree of an MT7620 board; the board file overrides the shared one."""
    folder = tree / "trunk/linux-4.4.x/arch/mips/boot/dts/ralink"
    for name in (target["dts"] + ".dts", "mt7620a-padavan.dtsi"):
        found = re.findall(r"mtd-mac-address = <&\w+ (0x[0-9a-f]+)>;", (folder / name).read_text(encoding="utf-8"))
        if found:
            return int(found[-1], 16)
    fail("the device tree names no MAC address")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("tree", type=Path)
    parser.add_argument("--board", required=True)
    args = parser.parse_args()
    target = board(args.board)
    if target["image_format"] == "tplink-v3":
        print("PASS: the TP-Link code reads the MAC address from Romfile")
        return
    single, lan, wan = rc_offsets(args.tree, target)
    if not single and lan == wan:
        fail(f"LAN and WAN both use the address at {lan:#x}")
    if target["soc"] == "MT7620" and tree_offset(args.tree, target) != lan:
        fail(f"rc reads {lan:#x}, the Ethernet driver {tree_offset(args.tree, target):#x}")
    print(f"PASS: wired MAC addresses of {args.board}: LAN {lan:#x}, WAN "
          + ("derived from LAN" if single else f"{wan:#x}"))


if __name__ == "__main__":
    main()
