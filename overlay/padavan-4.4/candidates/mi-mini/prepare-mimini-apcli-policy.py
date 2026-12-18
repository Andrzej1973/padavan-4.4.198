#!/usr/bin/env python3
"""Prepare the manual Mi Mini WISP candidate in a disposable SDK."""

import argparse
from pathlib import Path


def prepare(source):
    marker = "char *\nget_apcli_wisp_ifname(void)"
    helper = """static int
mimini_apcli_selected(int is_5g)
{
	int is_wisp = is_5g ? is_apcli_wisp_wl() : is_apcli_wisp_rt();

	if (nvram_match("mimini_repeater", "0"))
		return !is_wisp;
	if (!nvram_match("mimini_repeater", "1"))
		return 1;
	return !get_ap_mode() && is_wisp &&
	       nvram_match("mimini_uplink_band", is_5g ? "5" : "2");
}

"""
    edits = [(marker, helper + marker)]
    for band, suffix in enumerate(("rt", "wl")):
        old = f"if (get_enabled_radio_{suffix}() && (i_mode_x == 3 || i_mode_x == 4)"
        edits.append((old, old.replace("if (", f"if (mimini_apcli_selected({band}) && ", 1)))
        old = f'if (radio_on && (i_mode_x == 3 || i_mode_x == 4) && (strlen(nvram_wlan_get({band}, "sta_ssid")) > 0))'
        stop_unselected = (
            f"if (!mimini_apcli_selected({band})) {{\n"
            "\t\tbr_add_del_if(IFNAME_BR, ifname_apcli, 0);\n"
            "\t\twif_control(ifname_apcli, 0);\n"
            "\t\treturn;\n"
            "\t}\n\n\t"
        )
        edits.append((old, stop_unselected + old))
    for old, new in edits:
        if source.count(old) != 1:
            raise ValueError(f"Unexpected RC anchor: {old}")
        source = source.replace(old, new, 1)
    return source


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = prepare(args.source.read_text())
    with args.output.open("x") as output:
        output.write(result)
