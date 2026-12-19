#!/usr/bin/env python3
"""Stage the Mi Mini board files in a prepared Padavan 4.4 SDK."""
import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdk", type=Path)
    parser.add_argument("kernel_config", type=Path,
                        help="Resolved MT7620 Mi Mini Linux 4.4 .config")
    args = parser.parse_args()
    boards = args.sdk / "trunk/configs/boards"
    target = boards / "MI-MINI"
    if not boards.is_dir() or target.exists() or target.is_symlink():
        parser.error("Expected an SDK board directory with no existing MI-MINI profile")

    kernel = args.kernel_config.read_text(encoding="utf-8")
    settings = set(kernel.splitlines())
    required = {"CONFIG_SOC_MT7620=y", "CONFIG_MI_MINI_RADIO=y",
                "CONFIG_BUILTIN_DTB=y", "CONFIG_MTD_SPLIT_FIRMWARE_NAME=\"firmware\""}
    if not required <= settings or "CONFIG_SOC_MT7621=y" in settings:
        parser.error("Expected a resolved Mi Mini MT7620 kernel configuration")

    root = Path(__file__).resolve().parents[4]
    donor = root / "reference/boards/nilabsent-padavan-ng/trunk/configs/boards"
    board = donor / "XIAOMI/MI-MINI"
    files = {name: (board / name).read_bytes() for name in ("board.h", "board.mk")}
    board_mk = files["board.mk"].decode("utf-8")
    if board_mk.count("CFLAGS += -DBOARD_MIMINI") != 1:
        parser.error("Expected the retained Mi Mini board marker")
    for key in ("BOARD_2G_IN_SOC", "BOARD_5G_IN_SOC",
                "BOARD_HAS_2G_RADIO", "BOARD_HAS_5G_RADIO"):
        if key + "=" in board_mk:
            parser.error("Unexpected existing Mi Mini radio override: " + key)
    if "USE_MTK_ESW" in board_mk or "CONFIG_RALINK_MT7620" in board_mk:
        parser.error("Unexpected existing Mi Mini switch override")
    board_mk += (
        "\n# MI-MINI uses integrated MT7620 2.4 GHz and PCIe MT7612E 5 GHz radios.\n"
        "override BOARD_2G_IN_SOC=1\n"
        "override BOARD_5G_IN_SOC=0\n"
        "override BOARD_HAS_2G_RADIO=1\n"
        "override BOARD_HAS_5G_RADIO=1\n"
        "CFLAGS += -DCONFIG_RALINK_MT7620 -DUSE_MTK_ESW -DUSE_SINGLE_MAC -DAP_MODE_LAN_TAGGED\n"
    )
    files["board.mk"] = board_mk.encode("utf-8")
    files["partitions.config"] = (donor / "pt_ralink_16m.config").read_bytes()
    files["kernel-4.4.x.config"] = kernel.encode("utf-8")

    target.mkdir()
    for name, content in files.items():
        (target / name).write_bytes(content)
    print(f"Staged MI-MINI board files in {target}")


if __name__ == "__main__":
    main()
