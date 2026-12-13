#!/usr/bin/env python3
"""Add Windows setup help to the Mi Mini Classic printer page."""
import argparse
from pathlib import Path


HELP = b"""
                                    <div class="alert alert-info" id="mi-mini-printer-windows-help">
                                        <strong>USB printer setup in Windows</strong>
                                        <p>Install the printer manufacturer's Windows driver. Add the printer using a Standard TCP/IP Port with the router's LAN address. Select RAW (port 9100) or LPR, according to the service enabled below.</p>
                                        <p>ASUS EZ Printer Sharing uses an ASUS Windows utility to connect to compatible routers. It can also provide scanning on supported multifunction printers. Scanning and detailed printer status require a compatible USB sharing mode, separate from RAW/LPR.</p>
                                        <p><a href="https://www.asus.com/event/network/Printer_Server/" target="_blank" rel="noopener noreferrer">ASUS Printer Setup Utility for Windows (download page)</a>. Compatibility with this Mi Mini firmware has not been verified.</p>
                                    </div>

"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdk", type=Path, help="prepared Mi Mini Padavan SDK root")
    args = parser.parse_args()
    page = args.sdk / "trunk/user/www/n56u_ribbon_fixed/Advanced_Printer_others.asp"
    source = page.read_bytes()
    if b'id="mi-mini-printer-windows-help"' in source:
        return

    # Insert immediately before the RAW/LPR controls, after the tab navigation.
    anchor = b'                                    <div id="tabMenu" class="submenuBlock"></div>'
    if source.count(anchor) != 1 or b'name="rawd_enable"' not in source:
        parser.error(f"unexpected Classic printer page layout: {page}")

    newline = b"\r\n" if anchor + b"\r\n" in source else b"\n"
    page.write_bytes(source.replace(anchor + newline, anchor + newline + HELP.replace(b"\n", newline), 1))


if __name__ == "__main__":
    main()
