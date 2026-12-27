#!/usr/bin/env python3
"""Connect the Classic USB HID selector to the SDK kernel configuration."""
import argparse
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("configure", type=Path)
path = parser.parse_args().configure
text = path.read_text(encoding="utf-8")
anchor = 'cp -fL "$kernel_cf" "$kernel_tf"\n'
if text.count(anchor) != 1 or "# Classic USB HID policy" in text:
    raise SystemExit("Unexpected SDK kernel configuration copy")
policy = '''# Classic USB HID policy
if [ "$CONFIG_FIRMWARE_ENABLE_USB" = y ] && [ "$CONFIG_FIRMWARE_INCLUDE_HID" = y ]; then
    "$ROOTDIR/$CONFIG_LINUXDIR/scripts/config" --file "$kernel_tf" \
        --enable INPUT --enable HID --enable HID_GENERIC --enable USB_HID || exit 1
fi
'''
path.write_text(text.replace(anchor, anchor + policy), encoding="utf-8")
