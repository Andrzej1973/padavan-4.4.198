#!/usr/bin/env python3
"""Adapt the rc, httpd and Classic sources of a WR1200JS tree to the ASUS RT-N56U A1.

    prepare-user.py <sdk>

Run it after the WR1200JS recipe and the board binding. The services stay those
of WR1200JS. This changes what the hardware and the smaller image do differently:
- the WAN role moves through the RTL8367M driver, which takes the socket number;
- options that the switch and the radio drivers do not have leave the pages and
  the backend: hardware NAT, hardware IGMP snooping, 802.11k/v/r and the
  signal thresholds that disconnect or reject weak clients;
- the image has no OpenSSL, so DDNS does not offer HTTPS;
- a USB printer that is present at boot gets its spooler.
"""
import importlib.util
import re
import sys
from pathlib import Path

PAGES = "www/n56u_ribbon_fixed"
THRESHOLDS = ("KickStaRssiLow", "AssocReqRssiThres")


def load(name):
    path = Path(__file__).resolve().parents[1] / name
    spec = importlib.util.spec_from_file_location(path.stem.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


mt7620 = load("mt7620/prepare-user.py")
prune_page = load("prepare-mt7610-web.py").prune_page
edit = mt7620.edit

WAN_SET = '''
/* The driver takes the socket itself: 0 is WAN, 1 to 4 are LAN1 to LAN4. */
int phy_wan_port_x_set(unsigned int port_x)
{
	return rtl8367_ioctl(RTL8367_IOCTL_WAN_PORT_X_SET, 0, &port_x);
}
'''
WAN_SHOW = '''static int show_wan_port_x(void)
{
	unsigned int port_x = 0;
	int retVal = rtl8367_ioctl(RTL8367_IOCTL_WAN_PORT_X_GET, 0, &port_x);

	if (retVal == 0)
		printf("%u\\n", port_x);

	return retVal;
}

'''
WAN_COMMANDS = '''
	case RTL8367_IOCTL_WAN_PORT_X_SET:
		if (rtl8367_ioctl(cmd, 0, &arg) != 0)
			return 1;
		return show_wan_port_x();

	case RTL8367_IOCTL_WAN_PORT_X_GET:
		return show_wan_port_x();
'''
NO_HW_NAT = '''	/* No hardware NAT here. A value of another firmware would hide the WAN traffic counters. */
	if (nvram_get_int("hw_nat_mode") != 0)
		nvram_set("hw_nat_mode", "0");

'''
PRINTERS = '''#if defined(USE_USB_SUPPORT)
	/* A printer found by the early mdev scan may not emit another event. */
	restart_usb_printer_spoolers();
#endif
'''


def drop_settings(path, *keys):
    """Remove settings from the list that httpd accepts."""
    source = path.read_text(encoding="utf-8")
    for key in keys:
        source, count = re.subn(rf'(?m)^[ \t]*\{{"{key}", "", NULL, \w+ ?\}},[ \t]*\n', "", source)
        if count != 1:
            raise SystemExit(f"Expected one {key} setting in httpd, found {count}")
    path.write_text(source, encoding="utf-8", newline="\n")


def switch(user):
    path = user / "rc/switch_rtl8367.c"
    source = path.read_text(encoding="utf-8")
    bridge = mt7620.between(source, "int phy_bridge_mode(", "\n}\n") + "\n}\n"
    edit(path, (bridge, bridge + WAN_SET),
         ("static int asic_reg_get(", WAN_SHOW + "static int asic_reg_get("),
         ('	"   64 [MASK] [DATA] Create VLAN entry\\n"\n',
          '	"   64 [MASK] [DATA] Create VLAN entry\\n"\n'
          '	"   66 [0..4]        Move the WAN role to a socket\\n"\n'
          '	"   67               Show the socket with the WAN role\\n"\n'),
         ("		return show_vlan_pvid_wan();\n", "		return show_vlan_pvid_wan();\n" + WAN_COMMANDS))
    path = user / "httpd/switch_rtl8367.c"
    edit(path, ("static int rtl8367_ioctl(", "int rtl8367_ioctl("))
    path = user / "httpd/web_ex.c"
    source = path.read_text(encoding="utf-8")
    table = re.search(r"static const unsigned char socket_phy\[\] = \{[ 0-9,]+\};", source)
    if not table:
        raise SystemExit("httpd has no socket table")
    edit(path, ("#include <mtk_esw/ioctl.h>", "#include <rtl8367_ioctl.h>"),
         ("extern int mtk_esw_ioctl(", "extern int rtl8367_ioctl("),
         ("mtk_esw_ioctl(MTK_ESW_IOCTL_WAN_PORT_X_GET", "rtl8367_ioctl(RTL8367_IOCTL_WAN_PORT_X_GET"),
         (table[0], "static const unsigned char socket_phy[] = { 0, 1, 2, 3, 4 }; /* the driver answers with the socket */"))


def hardware(user):
    edit(user / "shared/cflags.mk", ("CFLAGS += -DUSE_HW_NAT\n", ""), ("CFLAGS += -DUSE_IPV6_HW_NAT\n", ""))
    path = user / "shared/defaults.c"
    edit(path, ('{ "hw_nat_mode", "2" }', '{ "hw_nat_mode", "0" }'), ('{ "ether_m2u", "2" }', '{ "ether_m2u", "0" }'))
    path = user / "rc/net_lan.c"
    source = path.read_text(encoding="utf-8")
    bridge = mt7620.between(source, "init_bridge(int is_ap_mode)\n", "	if (!is_ap_mode)\n", source.index("\nvoid\ninit_bridge(int"))
    edit(path, (bridge, bridge + NO_HW_NAT))
    snooping = '                                                    <option value="2" <% nvram_match_x("", "ether_m2u", "2", "selected"); %>>HW IGMP/MLD snooping (*)</option>\n'
    edit(user / PAGES / "Advanced_IPTV_Content.asp", (snooping, ""))
    # LPR and u2ec are not in the image; the other printing settings stay.
    drop_settings(user / "httpd/variables.c", "lprd_enable", "u2ec_enable")
    drop_settings(user / "httpd/variables.c", "hw_nat_mode",
                  *(f"{radio}_HT_80211{name}" for radio in ("rt", "wl") for name in ("KV", "R")))
    for page in ("Advanced_WAdvanced2g_Content.asp", "Advanced_WAdvanced_Content.asp"):
        path = user / PAGES / page
        source = path.read_text(encoding="utf-8")
        for row in ("row_80211kv", "row_80211r"):
            source, rows = re.subn(rf'\s*<tr id="{row}">.*?</tr>', "", source, flags=re.S)
            source, calls = re.subn(rf'(?m)^[ \t]*showhide_div\("{row}", 1\);[ \t]*\r?\n', "", source)
            if (rows, calls) != (1, 1):
                raise SystemExit(f"Expected one {row} with one visibility call in {page}")
        path.write_text(source, encoding="utf-8", newline="\n")
    # The steering profile guard names the radios of other boards.
    edit(user / "rc/ralink.c", ("#elif !defined(BOARD_MIMINI) && ", "#elif !defined(CONFIG_RALINK_RT3883) && "))
    # Both radios speak the MT7612E steering protocol.
    edit(user / "wr-band-steering/Makefile",
         ("include package.mk\n", "CPPFLAGS += -DWR_BAND_2G_PROTOCOL=WR_MT76X2\ninclude package.mk\n"))
    anchor = "\tstart_services_once(is_ap_mode);\n"
    edit(user / "rc/rc.c", (anchor, anchor + PRINTERS))


def thresholds(user):
    """Neither radio driver has the RSSI limits of the MediaTek drivers."""
    path = user / "rc/net_wifi.c"
    source = path.read_text(encoding="utf-8")
    for radio, page in (("rt", "Advanced_Wireless2g_Content.asp"), ("wl", "Advanced_Wireless_Content.asp")):
        names = tuple(f"{radio}_{name}" for name in THRESHOLDS)
        drop_settings(user / "httpd/variables.c", *names)
        page = user / PAGES / page
        page.write_text(prune_page(page.read_text(encoding="utf-8"), names), encoding="utf-8", newline="\n")
        for name, full in zip(THRESHOLDS, names):
            for line in (rf'doSystem\("iwpriv %s set %s=%d", wifname, "{name}", {full}\);',
                         rf'int {full} = \w+\("{full}"\);'):
                source, count = re.subn(rf"(?m)^[ \t]*{line}\r?\n", "", source)
                if count != 1:
                    raise SystemExit(f"Expected one startup line of {full}, found {count}")
    path.write_text(source, encoding="utf-8", newline="\n")


def openssl(trunk):
    """The SDK always builds OpenSSL. Without it wpa_supplicant uses its own cryptography."""
    path = trunk / "libs/Makefile"
    source = path.read_text(encoding="utf-8")
    source, count = re.subn(r"(?m)^dir_y[ \t]*\+= libssl\n", "", source)
    if count != 1:
        raise SystemExit("Unexpected OpenSSL recipe in the SDK")
    # The 802.1X key handling uses RC4, which its Makefile requests only together with WPA.
    line = "\techo CONFIG_INTERNAL_RC4=y >> $(SRC_NAME)/.config\n"
    edit(trunk / "user/wpa_supplicant/Makefile", (line, line + "\techo NEED_RC4=y >> $(SRC_NAME)/.config\n"))
    path.write_text(source, encoding="utf-8", newline="\n")


def ddns(user):
    """inadyn is built without TLS: no HTTPS updates and no HTTPS address lookup."""
    drop_settings(user / "httpd/variables.c", "ddns_ssl", "ddns2_ssl")
    edit(user / "httpd/web_ex.c", ("	int has_ddns_ssl = 1;\n", "	int has_ddns_ssl = 0;\n"))
    path = user / "rc/services_ex.c"
    source = path.read_text(encoding="utf-8")
    lookup = mt7620.between(source, "} checkip_urls[] = {", "\n};")
    urls = re.findall(r'\{ "[^"]*",\s*"[^"]*"\s*, (true|false)\s*\}', lookup)
    tls = [index for index, value in enumerate(urls) if value == "true"]
    if urls[:1] != ["false"] or not tls or len(urls) != lookup.count("{ \""):
        raise SystemExit("Unexpected address lookup table of DDNS")
    source, count = re.subn(r'nvram_get_int\("ddns2?_ssl"\)', "0", source)
    if not count or re.search(r'"ddns2?_ssl"', source):
        raise SystemExit("Unexpected DDNS HTTPS settings in rc")
    path.write_text(source, encoding="utf-8", newline="\n")
    anchor = '	i_ddns2_checkip = nvram_safe_get_int("ddns2_checkip", 0, 0, i_max);\n'
    edit(path, (anchor, anchor + "	if (checkip_urls[i_ddns1_checkip].ssl)\n		i_ddns1_checkip = 0;\n"
                                 "	if (checkip_urls[i_ddns2_checkip].ssl)\n		i_ddns2_checkip = 0;\n"))
    path = user / PAGES / "Advanced_DDNS_Content.asp"
    source = path.read_text(encoding="utf-8")
    for key in ("ddns_checkip", "ddns2_checkip"):
        for index in tls:
            source, count = re.subn(rf'(?m)^[ \t]*<option value="{index}" <% nvram_match_x\("", "{key}", "{index}",[ ]?"selected"\); %>>.*</option>[ \t]*\r?\n',
                                    "", source)
            if count != 1:
                raise SystemExit(f"Expected one address lookup {index} of {key}, found {count}")
    path.write_text(source, encoding="utf-8", newline="\n")


def main():
    user = Path(sys.argv[1]).resolve() / "trunk/user"
    switch(user)
    hardware(user)
    thresholds(user)
    ddns(user)
    openssl(user.parent)
    print("PASS: RT3883 user space prepared on the WR1200JS services")


if __name__ == "__main__":
    main()
