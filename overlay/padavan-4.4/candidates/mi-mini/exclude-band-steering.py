#!/usr/bin/env python3
"""Exclude Band Steering from the Mi Mini image until both radios support it.

Project rule: Band Steering is built, shown and applied only when every radio
of the board supports it. On Mi Mini the 5 GHz MT7612E has a vendor Band
Steering path, but support on the 2.4 GHz MT7620A (rt2860v2) is not
established, and the image kernel does not select CONFIG_RT_BAND_STEERING.

The pinned Classic still enables support_5g_band_steering() for any MT7612,
shows a Band Steering row, accepts wl_band_steering and rt_band_steering, and
RC writes BandSteering=1 into the 5 GHz profile from wl_band_steering.
Prepare removes all of that. --verify-image checks the built tree and ROMFS.
"""
import argparse
import re
from pathlib import Path

PAGES = {"user/www/n56u_ribbon_fixed/Advanced_WAdvanced2g_Content.asp": "2g",
         "user/www/n56u_ribbon_fixed/Advanced_WAdvanced_Content.asp": "5g"}
VARIABLES = "user/httpd/variables.c"
WEB_EX = "user/httpd/web_ex.c"
RALINK = "user/rc/ralink.c"
KEYS = {"rt_band_steering": "EVM_RESTART_WIFI2", "wl_band_steering": "EVM_RESTART_WIFI5"}
RC_ANCHOR = '\t\tif (nvram_wlan_get_int(1, "band_steering"))\n'
RC_EXCLUDED = '\t\tif (0) /* Mi Mini: Band Steering excluded until both radios support it */\n'


def once(pattern, replacement, text, what, flags=re.M | re.S):
    text, count = re.subn(pattern, replacement, text, count=1, flags=flags)
    if count != 1:
        raise SystemExit(f"Expected exactly one {what}")
    return text


def prepare(trunk):
    for relative, band in PAGES.items():
        path = trunk / relative
        page = path.read_text(encoding="utf-8")
        page = once(r"\s*<tr id=\"row_band_steering\" style=\"display:none\">.*?</tr>", "", page,
                    f"Band Steering row in {relative}")
        page = once(r"^[ \t]*if \(support_" + band + r"_band_steering\(\)\)\r?\n[ \t]*showhide_div\(\"row_band_steering\", 1\);[ \t]*\r?\n",
                    "", page, f"Band Steering visibility block in {relative}")
        path.write_text(page, encoding="utf-8", newline="")

    path = trunk / VARIABLES
    variables = path.read_text(encoding="utf-8")
    for key, event in KEYS.items():
        variables = once(r"^[ \t]*\{\"" + key + r"\", \"\", NULL, " + event + r" ?\},[ \t]*\r?\n", "", variables,
                         f"{key} HTTP variable")
    path.write_text(variables, encoding="utf-8", newline="")

    path = trunk / WEB_EX
    web_ex = path.read_text(encoding="utf-8")
    for band in ("2g", "5g"):
        web_ex = once(r"^\tint has_" + band + r"_band_steering = 1;$", f"\tint has_{band}_band_steering = 0;", web_ex,
                      f"active {band} Band Steering capability", flags=re.M)
    path.write_text(web_ex, encoding="utf-8", newline="")

    path = trunk / RALINK
    ralink = path.read_text(encoding="utf-8")
    if ralink.count(RC_ANCHOR) != 1:
        raise SystemExit("Expected exactly one 5 GHz BandSteering profile emitter")
    path.write_text(ralink.replace(RC_ANCHOR, RC_EXCLUDED, 1), encoding="utf-8", newline="")
    print("Mi Mini: Band Steering excluded from Classic, httpd, capability flags and RC profile")


def verify(trunk):
    problems = []
    for relative in PAGES:
        page = (trunk / "romfs/www" / Path(relative).name).read_text(encoding="utf-8")
        problems += [f"{Path(relative).name}: {token}" for token in ("row_band_steering", "band_steering\"")
                     if token in page]
    variables = (trunk / VARIABLES).read_text(encoding="utf-8")
    problems += [key for key in KEYS if f'"{key}"' in variables]
    web_ex = (trunk / WEB_EX).read_text(encoding="utf-8")
    problems += [f"has_{band}_band_steering" for band in ("2g", "5g")
                 if not re.search(r"^\tint has_" + band + r"_band_steering = 0;$", web_ex, re.M)
                 or re.search(r"^\tint has_" + band + r"_band_steering = 1;$", web_ex, re.M)]
    if RC_EXCLUDED not in (trunk / RALINK).read_text(encoding="utf-8"):
        problems.append("RC BandSteering emitter")
    config = (trunk / "linux-4.4.x/.config").read_text(encoding="utf-8")
    if "CONFIG_RT_BAND_STEERING=y" in config.splitlines():
        problems.append("CONFIG_RT_BAND_STEERING")
    problems += [str(path.relative_to(trunk)) for path in (trunk / "linux-4.4.x/drivers/net/wireless/mediatek").rglob("ap_band_steering.o")]
    romfs = trunk / "romfs"
    problems += [str(path.relative_to(trunk)) for path in romfs.rglob("*")
                 if path.is_file() and re.search(r"band-steering|bndstrg", path.name, re.I)]
    if problems:
        raise SystemExit("Mi Mini image still contains Band Steering: " + ", ".join(problems))
    print("PASS Mi Mini image has no Band Steering in kernel, ROMFS, Classic, httpd or RC")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdk", type=Path, help="Mi Mini Padavan SDK root (contains trunk/)")
    parser.add_argument("--verify-image", action="store_true")
    args = parser.parse_args()
    trunk = args.sdk / "trunk"
    verify(trunk) if args.verify_image else prepare(trunk)


if __name__ == "__main__":
    main()
