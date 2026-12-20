#!/usr/bin/env python3
"""Stage the pinned MT7610E source and add its second-radio choice to the SNR SDK."""

import argparse
from pathlib import Path
import subprocess
import tarfile


DONOR_REVISION = "d2c5846299949c57a4e867284069900b561dd2a4"
DONOR_PATH = "trunk/proprietary/rt_wifi/rtpci/3.0.X.X"
DRIVER_TREES = {
    "mt7610": "035c10d3ed789896c5a77dddd71cca4564ec4e87",
    "mt7610_ap": "3f9dcb5896807c2d5f226419d64b059553684d9d",
}


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise SystemExit(f"Unexpected MT7610E source anchor: {old.strip()}")
    return text.replace(old, new, 1)


def stage(sdk, donor):
    trunk = sdk / "trunk"
    if 'CONFIG_FIRMWARE_PRODUCT_ID="SNR-ME1"' not in (trunk / ".config").read_text().splitlines():
        raise SystemExit("MT7610E staging requires the SNR-ME1 firmware config")
    wireless = trunk / "linux-4.4.x/drivers/net/wireless/mediatek"
    kconfig = wireless / "Kconfig"
    makefile = wireless / "Makefile"
    config = kconfig.read_text()
    rules = makefile.read_text()
    if "MT7610_AP" in config + rules or any((wireless / name).exists() for name in DRIVER_TREES):
        raise SystemExit("MT7610E support is already present in the SDK")
    choice = '\tconfig RT_SECOND_IF_MT7612E\n'
    config = replace_once(config, choice, '\tconfig RT_SECOND_IF_MT7610E\n\tbool "MT7610E"\n\n' + choice)
    default = '\tdefault 7612 if RT_SECOND_IF_MT7612E\n'
    config = replace_once(config, default, '\tdefault 7610 if RT_SECOND_IF_MT7610E\n' + default)
    section = 'if (FIRST_IF_MT7602E || RT_SECOND_IF_MT7612E)\n'
    config = replace_once(config, section,
                          'if RT_SECOND_IF_MT7610E\n'
                          'source "drivers/net/wireless/mediatek/mt7610_ap/Kconfig"\n'
                          'endif\n\n' + section)
    module = 'obj-$(CONFIG_MT76X2_AP) += mt76x2_ap/\n'
    rules = replace_once(rules, module, 'obj-$(CONFIG_MT7610_AP) += mt7610_ap/\n' + module)

    for name, expected in DRIVER_TREES.items():
        actual = subprocess.check_output(
            ["git", "-C", str(donor), "rev-parse", f"{DONOR_REVISION}:{DONOR_PATH}/{name}"],
            text=True,
        ).strip()
        if actual != expected:
            raise SystemExit(f"Unexpected tree ID for {name}: {actual}")

    for name, tree_id in DRIVER_TREES.items():
        with subprocess.Popen(
            ["git", "-C", str(donor), "archive", "--format=tar", f"--prefix={name}/", tree_id],
            stdout=subprocess.PIPE,
        ) as process:
            with tarfile.open(fileobj=process.stdout, mode="r|") as archive:
                archive.extractall(wireless, filter="data")
            if process.wait():
                raise SystemExit(f"Cannot extract donor tree {name}")

    driver_rules = wireless / "mt7610_ap/Makefile"
    text = driver_rules.read_text()
    old = "drivers/net/wireless/ralink/$(RT_DRV_DIR)/"
    for directory in ("include", "ate/include"):
        text = replace_once(text, old + directory + "\n",
                            "drivers/net/wireless/mediatek/$(RT_DRV_DIR)/" + directory + "\n")
    driver_rules.write_text(text)
    kconfig.write_text(config)
    makefile.write_text(rules)
    print("Staged pinned MT7610E sources; target compilation is required")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdk", type=Path)
    parser.add_argument("donor", type=Path)
    args = parser.parse_args()
    stage(args.sdk, args.donor)
