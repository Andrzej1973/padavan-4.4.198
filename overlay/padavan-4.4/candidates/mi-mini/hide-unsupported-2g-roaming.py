#!/usr/bin/env python3
"""Hide 2.4 GHz 802.11k/v/r controls that the Mi Mini MT7620A driver cannot provide.

The Mi Mini 2.4 GHz radio uses rt2860v2 from nilabsent/padavan-ng
rtsoc/2.7.X.X. That driver has no RRM, WNM or FT implementation
(no rrm.c, wnm.c, ft.c or ap_ftkd.c; only the dot11r_ft.h header), and its
Makefile selects none of them. The Classic 2.4 GHz page shows the
rt_HT_80211KV and rt_HT_80211R selectors unconditionally, so remove the rows
and the HTTP form variables. The factory defaults (0) stay, so RC keeps
writing zero values that the driver ignores. The 5 GHz controls are unchanged.
"""
import argparse
import re
from pathlib import Path

PAGE = "user/www/n56u_ribbon_fixed/Advanced_WAdvanced2g_Content.asp"
ROMFS_PAGE = "romfs/www/Advanced_WAdvanced2g_Content.asp"
VARIABLES = "user/httpd/variables.c"
KEYS = ("rt_HT_80211KV", "rt_HT_80211R")
ROWS = ("row_80211kv", "row_80211r")


def prepare(trunk):
    page_path = trunk / PAGE
    page = page_path.read_text(encoding="utf-8")
    for row in ROWS:
        page, count = re.subn(r"\s*<tr id=\"" + row + r"\">.*?</tr>", "", page, count=1, flags=re.S)
        if count != 1:
            raise SystemExit(f"Expected exactly one {row} row in {PAGE}")
        # The visibility call only runs for MT7615/MT7915, but drop it with its row.
        page, count = re.subn(r"(?m)^[ \t]*showhide_div\(\"" + row + r"\", 1\);[ \t]*\r?\n", "", page, count=1)
        if count != 1:
            raise SystemExit(f"Expected exactly one {row} visibility call in {PAGE}")
    page_path.write_text(page, encoding="utf-8", newline="")

    variables_path = trunk / VARIABLES
    variables = variables_path.read_text(encoding="utf-8")
    for key in KEYS:
        variables, count = re.subn(
            r"(?m)^[ \t]*\{\"" + key + r"\", \"\", NULL, EVM_RESTART_WIFI2 ?\},[ \t]*\r?\n", "", variables, count=1)
        if count != 1:
            raise SystemExit(f"Expected exactly one {key} HTTP variable in {VARIABLES}")
    variables_path.write_text(variables, encoding="utf-8", newline="")
    print("Mi Mini: hid unsupported 2.4 GHz 802.11k/v/r controls; 5 GHz controls unchanged")


def verify(trunk):
    page = (trunk / ROMFS_PAGE).read_text(encoding="utf-8")
    variables = (trunk / VARIABLES).read_text(encoding="utf-8")
    problems = [row for row in ROWS if row in page]
    problems += [key for key in KEYS if f'name="{key}"' in page or f'"{key}"' in variables]
    if problems:
        raise SystemExit("Mi Mini image still exposes unsupported 2.4 GHz roaming: " + ", ".join(problems))
    print("PASS Mi Mini 2.4 GHz 802.11k/v/r controls absent from ROMFS page and HTTP variables")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdk", type=Path, help="Mi Mini Padavan SDK root (contains trunk/)")
    parser.add_argument("--verify-image", action="store_true")
    args = parser.parse_args()
    trunk = args.sdk / "trunk"
    verify(trunk) if args.verify_image else prepare(trunk)


if __name__ == "__main__":
    main()
