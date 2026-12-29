#!/usr/bin/env python3
"""Stage SNR-CPE-ME1 and its MT7610E radio in a tree prepared by the WR1200JS recipe."""
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OVERLAY = ROOT / ".internal/firmware/overlay/padavan-4.4/trunk"
BOARD = "SNR-ME1"
MAC_ANCHOR = "get_wired_mac_e2p_offset(int is_wan)\n{\n#if defined (BOARD_N14U) || defined (BOARD_N11P)"


def replace_once(text, old, new, what):
    if text.count(old) != 1:
        raise SystemExit("Unexpected SNR source: " + what)
    return text.replace(old, new, 1)


def kernel_config():
    """The 16 MiB SPI board with one USB port, with the SNR switch ports and second radio."""
    base = (OVERLAY / "configs/boards/RT-AC1200GU/kernel-4.4.x.config").read_text(encoding="utf-8")
    overrides = (OVERLAY / "configs/boards" / BOARD / "kernel-4.4.x.fragment").read_text(encoding="utf-8")
    keys = {line.split("=")[0] for line in overrides.splitlines()}
    kept = []
    for line in base.splitlines():
        match = re.match(r"(?:# )?(CONFIG_[A-Za-z0-9_]+)", line)
        if match and (match[1] in keys or match[1].startswith("CONFIG_MT76X2_AP")):
            continue
        kept.append(line)
    return "\n".join(kept) + "\n" + overrides


def stage(sdk, donor):
    trunk = sdk / "trunk"
    folder = trunk / "configs/boards" / BOARD
    device_tree = Path("linux-4.4.x/arch/mips/boot/dts/ralink/snr-me1.dts")
    if folder.exists() or (trunk / ".config").exists() or (trunk / device_tree).exists():
        raise SystemExit("Expected a tree without SNR-ME1")
    ralink = trunk / "user/rc/ralink.c"
    source = replace_once(ralink.read_text(encoding="utf-8"), MAC_ANCHOR, MAC_ANCHOR.replace(
        "#if ", "#if defined (BOARD_SNRME1)\n\treturn is_wan ? 0xe006 : 0xe000;\n#elif ", 1), "wired MAC offsets")
    folder.mkdir()
    for name in ("board.h", "board.mk"):
        shutil.copyfile(OVERLAY / "configs/boards" / BOARD / name, folder / name)
    (folder / "kernel-4.4.x.config").write_text(kernel_config(), encoding="utf-8", newline="\n")
    shutil.copyfile(OVERLAY / device_tree, trunk / device_tree)
    shutil.copyfile(ROOT / ".internal/firmware/boards/profiles/snr-me1.config", trunk / ".config")
    ralink.write_text(source, encoding="utf-8", newline="\n")

    wireless = trunk / "linux-4.4.x/drivers/net/wireless/mediatek"
    for command in (("tools/prepare-snr-me1-radio.py", sdk, donor),
                    ("tools/prepare-mt7610-wnm.py", "driver", wireless),
                    ("tools/prepare-mt7610-wnm.py", "web", sdk),
                    ("tools/prepare-mt7610-web.py", "prepare", sdk),
                    ("tools/band-steering/prepare-mt7610-grant-readback.py", wireless / "mt7610")):
        subprocess.run([sys.executable, str(ROOT / command[0]), *map(str, command[1:])], check=True)
    # The coordinator speaks the MT7610E message protocol on 5 GHz.
    package = trunk / "user/wr-band-steering/Makefile"
    package.write_text(replace_once(
        package.read_text(encoding="utf-8"), "include package.mk\n",
        "CPPFLAGS += -DWR_BAND_5G_PROTOCOL=WR_MT7610\ninclude package.mk\n", "Band Steering package"),
        encoding="utf-8", newline="\n")
    print("Staged SNR-ME1 with MT7603E and MT7610E")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdk", type=Path)
    parser.add_argument("--donor", type=Path, default=ROOT / "amnezia-source",
                        help="checkout of the pinned Nilabsent revision")
    args = parser.parse_args()
    stage(args.sdk.resolve(), args.donor.resolve())
