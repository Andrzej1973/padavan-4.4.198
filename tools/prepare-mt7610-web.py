#!/usr/bin/env python3
"""Remove 5 GHz controls that the MT7610E driver does not implement.

The shared pages are written for MT7612E. The MT7610E driver has no RSSI
thresholds, no 802.11r and no Green AP command, so the pages, the HTTP
variables and the startup commands must not offer them.
"""
import argparse
import re
from pathlib import Path

WWW = "n56u_ribbon_fixed"
CONTROLS = {
    "Advanced_Wireless_Content.asp": ("wl_KickStaRssiLow", "wl_AssocReqRssiThres"),
    "Advanced_WAdvanced_Content.asp": ("wl_HT_80211R", "wl_greenap"),
}
COMMANDS = (b"KickStaRssiLow", b"AssocReqRssiThres", b"GreenAP", b"FtSupport")
ROW = re.compile(r"[ \t]*<tr\b(?:(?!<tr\b).)*?</tr>[ \t]*\r?\n", re.S)


def once(text, pattern, what):
    text, count = re.subn(pattern, "", text, flags=re.M)
    if count != 1:
        raise SystemExit(f"Unexpected MT7610E WebUI source, {count} matches: {what}")
    return text


def prune_page(text, controls):
    for control in controls:
        rows = [match for match in ROW.finditer(text) if f'name="{control}"' in match[0]]
        if len(rows) != 1:
            raise SystemExit(f"Expected one table row for {control}, found {len(rows)}")
        text = text[:rows[0].start()] + text[rows[0].end():]
    if "wl_greenap" in controls:
        text = once(text, r"^[ \t]*init_itoggle\('wl_greenap'\);\r?\n", "Green AP switch")
        text = once(text, r'^[ \t]*showhide_div\("row_greenap", 0\);\r?\n', "Green AP visibility")
        text = once(text, r'^[ \t]*showhide_div\("row_80211r", 1\);\r?\n', "802.11r visibility")
    for control in controls:
        if control in text:
            raise SystemExit("The page still uses " + control)
    return text


def prepare(sdk):
    user = sdk / "trunk/user"
    changed = {}
    for name, controls in CONTROLS.items():
        path = user / "www" / WWW / name
        changed[path] = prune_page(path.read_text(encoding="utf-8"), controls)
    variables = user / "httpd/variables.c"
    text = variables.read_text(encoding="utf-8")
    for controls in CONTROLS.values():
        for control in controls:
            text = once(text, r'^[ \t]*\{"' + control + r'", "", NULL, EVM_RESTART_WIFI5\},\r?\n', control)
    changed[variables] = text
    startup = user / "rc/net_wifi.c"
    text = startup.read_text(encoding="utf-8")
    for command in ("KickStaRssiLow", "AssocReqRssiThres"):
        text = once(text, r'^[ \t]*doSystem\("iwpriv %s set %s=%d", wifname, "' + command + r'", wl_' + command
                    + r"\);\r?\n", "startup " + command)
        text = once(text, r"^[ \t]*int wl_" + command + r" = \w+\(\"wl_" + command + r"\"\);\r?\n",
                    "startup value " + command)
    changed[startup] = text
    for path, text in changed.items():
        path.write_text(text, encoding="utf-8", newline="")
    print(f"MT7610E WebUI: removed {sum(map(len, CONTROLS.values()))} unsupported 5 GHz controls")


def verify(sdk):
    trunk = sdk / "trunk"
    romfs = trunk / "romfs"
    module, = (romfs / "lib/modules").rglob("mt7610_ap.ko")
    driver = module.read_bytes()
    # If a later driver gains one of these commands, its control has to return.
    present = [command.decode() for command in COMMANDS if command + b"\0" in driver]
    if present:
        raise SystemExit("The MT7610E driver now implements " + ", ".join(present))
    variables = (trunk / "user/httpd/variables.c").read_text(encoding="utf-8")
    for name, controls in CONTROLS.items():
        page = (romfs / "www" / name).read_text(encoding="utf-8")
        for control in controls:
            if control in page or f'"{control}"' in variables:
                raise SystemExit(f"The image still offers {control} for MT7610E")
    print("PASS: the image offers no 5 GHz control that MT7610E lacks")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=("prepare", "verify"))
    parser.add_argument("sdk", type=Path)
    args = parser.parse_args()
    (prepare if args.mode == "prepare" else verify)(args.sdk)
