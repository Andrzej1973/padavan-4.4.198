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
    files["partitions.config"] = (donor / "pt_ralink_16m.config").read_bytes()
    files["kernel-4.4.x.config"] = kernel.encode("utf-8")

    target.mkdir()
    for name, content in files.items():
        (target / name).write_bytes(content)
    print(f"Staged MI-MINI board files in {target}")


if __name__ == "__main__":
    main()
