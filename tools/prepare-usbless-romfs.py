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

peripheral_pages = (
    "Advanced_Modem_others.asp", "Advanced_Printer_others.asp",
    "Advanced_WebCam_others.asp", "Advanced_WebCam_Content.asp",
    "device-map/modem.asp", "device-map/printer.asp", "device-map/disk.asp",
)
for name in peripheral_pages:
    (www / name).unlink(missing_ok=True)

# Keep the storage settings landing page: the native menu uses it as the
# parent for Samba and FTP. Remove the peripheral tabs as matching pairs
# without shifting the native Classic group or tab indices.
state = www / "state.js"
navigation = state.read_text()
for array, entries in (
    ("tabtitle", ("<#menu5_4_4#>", "<#menu5_4_5#>")),
    ("tablink", ("Advanced_Modem_others.asp", "Advanced_Printer_others.asp")),
):
    pattern = rf"^([ \t]*{array}\[5\]\s*=.*)$"
    def hide_tabs(match):
        line = match.group(1)
        for entry in entries:
            line = line.replace(f'"{entry}"', '""')
        return line
    navigation, count = re.subn(pattern, hide_tabs, navigation, flags=re.M)
    if count != 1:
        raise SystemExit(f"Unexpected Classic storage navigation: {array}")
state.write_text(navigation)

# The router status page is the native fallback; a board without a 5 GHz radio
# has only the 2.4 GHz one. Keep it as the
# destination if a stale peripheral icon event ever reaches the page.
index = www / "index.asp"
device_map = index.read_text()
fallback = next((page for page in ("device-map/router.asp", "device-map/router2g.asp")
                 if (www / page).is_file()), None)
if fallback is None:
    raise SystemExit("Missing Classic router status frame fallback")
for page in peripheral_pages:
    if page.startswith("device-map/"):
        device_map = device_map.replace(page, fallback)
index.write_text(device_map)

for file in (state, index):
    rendered = file.read_text()
    if any(page in rendered for page in peripheral_pages):
        raise SystemExit(f"Classic navigation still refers to a removed page: {file.name}")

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
