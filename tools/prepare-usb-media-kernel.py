#!/usr/bin/env python3
"""Apply the camera and audio selectors whenever SDK configure copies a kernel config."""
import argparse
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("configure", type=Path)
path = parser.parse_args().configure
text = path.read_text(encoding="utf-8")
anchor = 'cp -fL "$kernel_cf" "$kernel_tf"\n'
if text.count(anchor) != 1 or "# Classic USB media policy" in text:
    raise SystemExit("Unexpected SDK kernel configuration copy")
policy = r'''# Classic USB media policy
if [ "$CONFIG_FIRMWARE_ENABLE_USB" = y ]; then
    if [ "$CONFIG_FIRMWARE_INCLUDE_UVC" = y ]; then
        "$ROOTDIR/$CONFIG_LINUXDIR/scripts/config" --file "$kernel_tf" \
            --module MEDIA_SUPPORT --enable MEDIA_CAMERA_SUPPORT --enable MEDIA_USB_SUPPORT \
            --module VIDEO_DEV --module USB_VIDEO_CLASS || exit 1
    fi
    if [ "$CONFIG_FIRMWARE_INCLUDE_AUDIO" = y ]; then
        "$ROOTDIR/$CONFIG_LINUXDIR/scripts/config" --file "$kernel_tf" \
            --module SOUND --module SND --enable SND_USB --module SND_USB_AUDIO || exit 1
    fi
fi
'''
path.write_text(text.replace(anchor, anchor + policy), encoding="utf-8")
