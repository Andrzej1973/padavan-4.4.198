#!/usr/bin/env python3
"""Adapt the rc, httpd and Classic sources of a WR1200JS tree to an MT7628 board.

    prepare-user.py <sdk> <product>

Run it after the WR1200JS recipe and the board binding. The services stay those
of WR1200JS. This changes what the hardware does differently:
- the WAN socket moves through swconfig (mimini-switch-stage), as on MT7620;
- with one radio, nothing asks for or shares settings with a 5 GHz one;
- with MT7610E, the 5 GHz pages offer what that driver has;
- without a VPN service, its pages and the links to them go too;
- behind a TP-Link bootloader, tplink.py adapts the update page and the MAC addresses;
- options that the switch and the radio driver do not have leave the pages and
  the backend: hardware NAT, hardware IGMP snooping, IPTV port and tagged WAN,
  energy efficient Ethernet, storm limits in Mbit/s and 2.4 GHz 802.11v;
- Band Steering speaks the protocols of the two drivers, or goes with its control
  from a board that leaves it out.
"""
import importlib.util
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1] / "recipient")]
import tplink
from registry import board
from tplink_image import SALT

PAGES = "www/n56u_ribbon_fixed"


def load(name):
    path = Path(__file__).resolve().parents[1] / name
    spec = importlib.util.spec_from_file_location(path.stem.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


mt7620 = load("mt7620/prepare-user.py")
mt7610 = load("prepare-mt7610-web.py")
prune_page = mt7610.prune_page
edit = mt7620.edit
STEERING_ROW = re.compile(r"[ \t]*<tr id=\"row_band_steering\".*?</tr>[ \t]*\n", re.S)
STORM = ("controlrate_unknown_unicast", "controlrate_unknown_multicast", "controlrate_multicast", "controlrate_broadcast")
SOCKET_ROWS = (
    '<tr>\n                                            <th><a class="help_tooltip" href="javascript:void(0);" onmouseover="openTooltip(this,7,22);"><#Layer3Forwarding_x_STB_itemname#>',
    '<tr>\n                                            <th width="50%"><#WAN_FilterVLAN#>',
)


def drop_settings(path, *patterns):
    """Remove settings from the list that httpd accepts."""
    source = path.read_text(encoding="utf-8")
    for key in patterns:
        source, count = re.subn(r'(?m)^[ \t]*\{"(?:' + key + r')", "", NULL, \w+ ?\},[ \t]*\n', "", source)
        if not count:
            raise SystemExit(f"httpd has no {key} setting")
    path.write_text(source, encoding="utf-8", newline="\n")


def switch(user, sockets):
    mt7620.switch(user)
    edit(user / "rc/net_lan.c", ('strcmp(mode, "1") != 0 && strcmp(mode, "2") != 0',
                                 f"(mode[0] < '1' || mode[0] > '{sockets - 1}' || mode[1])"))
    edit(user / "shared/cflags.mk", ("CFLAGS += -DUSE_HW_NAT\n", ""), ("CFLAGS += -DUSE_IPV6_HW_NAT\n", ""))
    drop_settings(user / "httpd/variables.c", r"wan_stb_\w+", r"vlan_(?:filter|(?:vid|pri|tag)_\w+)",
                  "hw_nat_mode", "ether_jumbo", "ether_eee", *STORM)
    # The pages read these fields, so the unsupported rows stay hidden.
    edit(user / PAGES / "Advanced_WAN_Content.asp",
         *((row, row.replace("<tr>", '<tr style="display:none">', 1)) for row in SOCKET_ROWS))
    path = user / PAGES / "Advanced_Switch_Content.asp"
    edit(path, ("\tinit_itoggle('ether_eee');\n", ""))
    path.write_text(prune_page(path.read_text(encoding="utf-8"), ("ether_eee",)), encoding="utf-8", newline="\n")
    path = user / PAGES / "Advanced_IPTV_Content.asp"
    source = path.read_text(encoding="utf-8")
    title = source.index("<#SwitchStorm#>")
    table = source.rindex("<table ", 0, title)
    if not all(f'name="{name}"' in source[table:source.index("</table>", title)] for name in STORM):
        raise SystemExit("Unexpected storm control table")
    source = source[:table] + '<table style="display:none" ' + source[table + len("<table "):]
    path.write_text(source, encoding="utf-8", newline="\n")
    edit(path, ('                                                    <option value="2" <% nvram_match_x("", "ether_m2u", "2", "selected"); %>>HW IGMP/MLD snooping (*)</option>\n', ""))


def steering(user):
    """The service speaks another protocol with each driver; see prepare-steering.py."""
    # The steering profile guard names the radios of other boards.
    edit(user / "rc/ralink.c", (
        "#elif !defined(BOARD_MIMINI) && ",
        "#elif defined(CONFIG_RALINK_MT7628)\n"
        "#if !defined(USE_WID_2G) || USE_WID_2G != 7628 || !defined(USE_WID_5G) || USE_WID_5G != 7610\n"
        '#error "MT7628 Band Steering requires the MT7628 radio and MT7610E"\n'
        "#endif\n"
        "#elif !defined(BOARD_MIMINI) && "))
    edit(user / "wr-band-steering/Makefile",
         ("include package.mk\n", "CPPFLAGS += -DWR_BAND_2G_PROTOCOL=WR_MT76X2 -DWR_BAND_5G_PROTOCOL=WR_MT7610\ninclude package.mk\n"))


def no_steering(user):
    """The service is not built, so its control goes too."""
    for band, name in (("2g", "Advanced_WAdvanced2g_Content.asp"), ("5g", "Advanced_WAdvanced_Content.asp")):
        path = user / PAGES / name
        source, count = STEERING_ROW.subn("", path.read_text(encoding="utf-8"))
        if count != 1:
            raise SystemExit("Unexpected Band Steering control")
        path.write_text(source, encoding="utf-8", newline="\n")
        edit(path, (f'\tif (support_{band}_band_steering())\n\t\tshowhide_div("row_band_steering", 1);\n', ""))
    drop_settings(user / "httpd/variables.c", "(?:rt|wl)_band_steering")
    source = (user / "httpd/web_ex.c").read_text(encoding="utf-8")
    source, count = re.subn(r"(?m)^(\tint has_[25]g_band_steering = )1;", r"\g<1>0;", source)
    if count != 2:
        raise SystemExit("Unexpected Band Steering capability")
    (user / "httpd/web_ex.c").write_text(source, encoding="utf-8", newline="\n")
    edit(user / PAGES / "Advanced_WAdvanced2g_Content.asp",
         ('<script type="text/javascript" src="/wr-band-status.js"></script>\n', ""))
    (user / PAGES / "wr-band-status.js").unlink()


def radio(user):
    # The driver has 802.11k and 802.11r, but no 802.11v.
    edit(user / PAGES / "Advanced_WAdvanced2g_Content.asp",
         ("<th><#WLANConfig11n_80211kv#></th>", "<th>802.11k (Radio Resource Management)</th>"))


def single_radio(user):
    # There is no second card, and an empty number breaks the preprocessor.
    line = "CFLAGS += -DUSE_WID_5G=$(CONFIG_RT_SECOND_CARD)\n"
    edit(user / "shared/cflags.mk", (line, "ifneq ($(CONFIG_RT_SECOND_CARD),)\n" + line + "endif\n"))
    # The settings of the 5 GHz radio keep their defaults, which say that it is on.
    edit(user / "httpd/ralink.c", ('int five_disabled = nvram_match("wl_radio_x", "0");',
                                   'int five_disabled = !BOARD_HAS_5G_RADIO || nvram_match("wl_radio_x", "0");'),
         # The collector asks a fixed pair of radios; the absent one stays unavailable.
         ("void wr_device_collect_rssi(", '#ifndef IFNAME_5G_MAIN\n#define IFNAME_5G_MAIN ""\n#endif\n'
                                          "void wr_device_collect_rssi("))
    # Nothing to share the main network with; the script of the page needs the field.
    row = "<tr><th><#WR_WIFI_SHARED_Label#></th><td>"
    edit(user / PAGES / "Advanced_Wireless2g_Content.asp", (row, row.replace("<tr>", '<tr style="display:none">', 1)))


def mt7610e(sdk):
    """5 GHz of SNR-CPE-ME1: 802.11v without 802.11k and 802.11r, no signal thresholds."""
    load("prepare-mt7610-wnm.py").prepare_web(sdk)
    mt7610.prepare(sdk)


def no_vpn(user, qr_code):
    """httpd hides the VPN menus without a VPN service; its pages and the links to them go too."""
    for name in ("vpnsrv.asp", "vpncli.asp", "vpn_clients.asp", "amneziawg.json",
                 # Without the Wi-Fi QR code only the VPN server page draws one.
                 *(() if qr_code else ("qrcode.min.js", "wifi-qrcode-renderer.js"))):
        (user / PAGES / name).unlink()
    edit(user / PAGES / "device-map/internet.asp",
         ('          <option value="../vpnsrv.asp"><#menu2#></option>\n', ""),
         ('          <option value="../vpncli.asp"><#menu6#></option>\n', ""))


def main():
    sdk, target = Path(sys.argv[1]).resolve(), board(sys.argv[2])
    user = sdk / "trunk/user"
    switch(user, len(target["ports"]))
    radio(user)
    if target["radio_5g"] == "none":
        single_radio(user)
    else:
        mt7610e(sdk)
    (no_steering if "WR_BAND_STEERING" in target["excluded"] else steering)(user)
    if {"WIREGUARD", "AMNEZIAWG"} <= set(target["excluded"]):
        no_vpn(user, "QRENCODE" not in target["excluded"])
    if "Performance" in target["profiles"]:
        # The profile compiles user space with -O2, but OpenSSL took -O3 and did not fit the flash.
        edit(sdk / "trunk/libs/libssl/3.5/Makefile", ("$(if $(CONFIG_CC_OPTIMIZE_FOR_SIZE),-Os,-O3)",
                                                      "$(if $(CONFIG_CC_OPTIMIZE_FOR_SIZE),-Os,-O2)"))
    if target["image_format"] == "tplink-v3":
        tplink.prepare(user, target, edit, SALT)
    print("PASS: MT7628 user space prepared on the WR1200JS services")


if __name__ == "__main__":
    main()
