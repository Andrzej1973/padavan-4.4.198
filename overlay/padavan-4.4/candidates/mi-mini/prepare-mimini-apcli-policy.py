#!/usr/bin/env python3
"""Prepare the manual Mi Mini WISP candidate in a disposable SDK."""

import argparse
from pathlib import Path


def prepare(source):
    marker = "char *\nget_apcli_wisp_ifname(void)"
    helper = """static int
mimini_uplink_auto(void)
{
	return nvram_match("mimini_uplink_band", "auto5") ||
	       nvram_match("mimini_uplink_band", "auto2");
}

static int
mimini_apcli_selected(int is_5g)
{
	int is_wisp = is_5g ? is_apcli_wisp_wl() : is_apcli_wisp_rt();

	if (nvram_match("mimini_repeater", "0"))
		return !is_wisp;
	if (!nvram_match("mimini_repeater", "1"))
		return 1;
	if (get_ap_mode() || !is_wisp)
		return 0;
	/* Automatic selection keeps both WISP profiles associated. */
	return mimini_uplink_auto() ||
	       nvram_match("mimini_uplink_band", is_5g ? "5" : "2");
}

static char *
mimini_wisp_ifname(int is_5g)
{
	int i_mode_x = is_5g ? get_mode_radio_wl() : get_mode_radio_rt();
	int enabled = is_5g ? get_enabled_radio_wl() : get_enabled_radio_rt();

	if (!enabled || (i_mode_x != 3 && i_mode_x != 4) ||
	    !mimini_apcli_selected(is_5g) ||
	    strlen(nvram_wlan_get(is_5g, "sta_ssid")) == 0)
		return NULL;
	return is_5g ? IFNAME_5G_APCLI : IFNAME_2G_APCLI;
}

"""
    # A Wi-Fi uplink uses only the selected band; automatic mode starts on
    # mimini_uplink_active, set by mimini-uplink, else on the preferred band.
    wisp_body = "{\n\tint i_mode_x;\n\n"
    wisp_select = wisp_body + """\tif (nvram_match("mimini_repeater", "1")) {
		int first = mimini_uplink_auto() ?
			(nvram_match("mimini_uplink_active", "2") ? 0 :
			 nvram_match("mimini_uplink_active", "5") ? 1 :
			 !nvram_match("mimini_uplink_band", "auto2")) :
			nvram_match("mimini_uplink_band", "5");
		char *ifname = mimini_wisp_ifname(first);

		if (!ifname && mimini_uplink_auto())
			ifname = mimini_wisp_ifname(!first);
		return ifname;
	}

"""
    edits = [(marker, helper + marker), (marker + "\n" + wisp_body, marker + "\n" + wisp_select)]
    for band, suffix in enumerate(("rt", "wl")):
        old = f"if (get_enabled_radio_{suffix}() && (i_mode_x == 3 || i_mode_x == 4)"
        edits.append((old, old.replace("if (", f"if (mimini_apcli_selected({band}) && ", 1)))
        # On a tree with the WR Band Steering service, prepare-radio-snapshot.py
        # has already routed this read through wr_radio_wlan_get.
        old = next((candidate for candidate in (
            f'if (radio_on && (i_mode_x == 3 || i_mode_x == 4) && (strlen({getter}({band}, "sta_ssid")) > 0))'
            for getter in ("nvram_wlan_get", "wr_radio_wlan_get")) if source.count(candidate) == 1),
            f"the band {band} APCLI start condition")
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
