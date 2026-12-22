#!/usr/bin/env python3
"""Remove peripheral-only Classic pages and reject USB payloads on USB-less boards."""

import argparse
import re
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("trunk", type=Path)
args = parser.parse_args()
trunk = args.trunk
firmware = (trunk / ".config").read_text().splitlines()
kernel = (trunk / "linux-4.4.x/.config").read_text().splitlines()
if "CONFIG_FIRMWARE_ENABLE_USB=n" not in firmware:
    raise SystemExit("Expected an explicitly USB-less firmware profile")
if not set(kernel).isdisjoint({
    "CONFIG_USB=y", "CONFIG_USB=m", "CONFIG_BLK_DEV_SD=y", "CONFIG_BLK_DEV_SD=m",
}):
    raise SystemExit("USB host or SCSI disk support is still enabled")

romfs = trunk / "romfs"
www = romfs / "www"
if not (www / "index.asp").is_file():
    raise SystemExit("Classic ROMFS was not staged")

for name in (
    "Advanced_Modem_others.asp", "Advanced_Printer_others.asp",
    "Advanced_WebCam_others.asp", "Advanced_WebCam_Content.asp",
    "Advanced_AiDisk_others.asp", "device-map/modem.asp",
    "device-map/printer.asp", "device-map/disk.asp",
):
    (www / name).unlink(missing_ok=True)

utilities = {
    "usbip", "usbipd", "wr-usbip", "p910nd", "lpd", "u2ec",
    "usb_modeswitch", "usb_modeswitch_dispatcher", "uqmi", "umbim",
    "mjpg_streamer", "uvc_stream", "ntfs-3g", "adb",
}
module = re.compile(r"(?:usb.*|uvcvideo|cdc[-_].*|qmi_wwan|rndis_host|vhci[-_]hcd|sd_mod|snd[-_]usb.*)\.ko(?:\.(?:gz|xz|zst))?")
for path in romfs.rglob("*"):
    if (path.is_file() or path.is_symlink()) and (
        (path.name in utilities and path.parent.name in {"bin", "sbin"})
        or module.fullmatch(path.name)
    ):
        raise SystemExit(f"Unexpected USB peripheral payload: {path.relative_to(romfs)}")

print("PASS: no USB peripheral payload and no peripheral-only Classic pages")
