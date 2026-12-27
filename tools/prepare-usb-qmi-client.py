#!/usr/bin/env python3
"""Stage the pinned Nilabsent uqmi client on kernels with raw-IP support."""
import argparse
from pathlib import Path
import shutil

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("sdk", type=Path)
parser.add_argument("donor", type=Path)
args = parser.parse_args()
kernel = args.sdk / "trunk/linux-4.4.x/drivers/net/usb/qmi_wwan.c"
if "DEVICE_ATTR_RW(raw_ip)" not in kernel.read_text(encoding="utf-8"):
    print("Keeping the SDK uqmi client on the legacy QMI driver")
    raise SystemExit(0)

target = args.sdk / "trunk/user/uqmi"
source = args.donor / "trunk/user/uqmi"
sdk_commands = (target / "commands.h").read_text(encoding="utf-8")
donor_commands = (source / "commands.h").read_text(encoding="utf-8")
wda_commands = (source / "commands-wda.h").read_text(encoding="utf-8")
wds_commands = (source / "commands-wds.h").read_text(encoding="utf-8")
if ("ctl_set_data_format, set-data-format" not in sdk_commands
        or "ctl_set_data_format, set-data-format" not in donor_commands
        or "wda-get-data-format" not in wda_commands
        or "wda-set-data-format" not in wda_commands
        or "get-current-settings" not in wds_commands):
    raise SystemExit("Unexpected SDK or donor QMI commands")

shutil.copytree(source, target, dirs_exist_ok=True)
print("Staged the pinned uqmi client with CTL, WDA and WDS settings support")
