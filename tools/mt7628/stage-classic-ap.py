#!/usr/bin/env python3
"""Stage Classic network lifecycle changes in the Mi Router 4C SDK only."""

import argparse
import re
from pathlib import Path


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("sdk", type=Path)
sdk = parser.parse_args().sdk
rc_dir = sdk / "trunk/user/rc"
boot_file = rc_dir / "rc.c"
wifi_file = rc_dir / "net_wifi.c"
link_file = rc_dir / "detect_link.c"
wan_file = rc_dir / "net_wan.c"
lan_file = rc_dir / "net_lan.c"
rc_header = rc_dir / "rc.h"
netutils_file = sdk / "trunk/user/shared/netutils.h"
boot = boot_file.read_text()
wifi = wifi_file.read_text()

boot_anchor = "\tstart_lan(is_ap_mode, 0);\n"
if boot.count(boot_anchor) != 1:
    raise SystemExit("Unexpected Classic LAN startup path")
boot_hook = "\trestart_wifi_rt(get_enabled_radio_rt() && is_radio_allowed_rt(), 0);\n"

bridge_anchor = "\tinit_bridge(is_ap_mode);\n"
if boot.count(bridge_anchor) != 1:
    raise SystemExit("Unexpected Classic bridge startup path")
switch_hook = """\t/* Keep Ethernet down unless the switch confirms LAN/WAN separation. */
\tif (eval("/sbin/configure-mi-4c-switch") != 0) {
\t\tlogmessage("Mi Router 4C", "Ethernet startup stopped: switch setup failed");
\t\treturn;
\t}
"""
bridge_hook = """\tif (init_bridge(is_ap_mode) != 0) {
\t\tifconfig(IFNAME_MAC, 0, NULL, NULL);
\t\tlogmessage("Mi Router 4C", "Ethernet startup stopped: bridge setup failed");
\t\treturn;
\t}
"""
boot = boot.replace(bridge_anchor, switch_hook + bridge_hook)

netutils = netutils_file.read_text()
for name, original, replacement in (
    ("IFNAME_MAC", "eth2", "eth0"),
    ("IFNAME_LAN", "eth2.1", "eth0.1"),
    ("IFNAME_WAN", "eth2.2", "eth0.2"),
):
    directive = re.compile(rf'^(#define {name}\s+)"{re.escape(original)}"$', re.M)
    netutils, count = directive.subn(lambda match: f'{match[1]}"{replacement}"', netutils)
    if count != 1:
        raise SystemExit(f"Unexpected Classic Ethernet interface definition: {name}")

restart = re.compile(
    r"^restart_wifi_rt\(int radio_on, int need_reload_conf\)\n\{\n\tstop_8021x_rt\(\);.*?^\}",
    re.M | re.S,
)
replacement = """restart_wifi_rt(int radio_on, int need_reload_conf)
{
\tint result;

\t(void) need_reload_conf;
\tif (radio_on)
\t\tresult = eval("/sbin/apply-mi-4c-ap.sh");
\telse
\t\tresult = eval("/sbin/apply-mi-4c-ap.sh", "--off");
\tif (result)
\t\tlogmessage("Mi Router 4C", "Could not apply the 2.4 GHz access point");
}"""
wifi, count = restart.subn(lambda _: replacement, wifi)
if count != 1:
    raise SystemExit("Unexpected Classic 2.4 GHz restart path")

status = re.compile(
    r"^is_radio_on_rt\(void\)\n\{\n#if defined\(USE_IWPRIV_RADIO_2G\).*?^\}",
    re.M | re.S,
)
wifi, count = status.subn(
    lambda _: 'is_radio_on_rt(void)\n{\n\treturn eval("/sbin/apply-mi-4c-ap.sh", "--status") == 0;\n}',
    wifi,
)
if count != 1:
    raise SystemExit("Unexpected Classic 2.4 GHz status path")

link = link_file.read_text()
timer = re.compile(
    r"^static void\ndl_on_timer\(void\)\n\{.*?(?=\n\tif \(!is_ap_mode\) \{\n\t\tdl_handle_link_wan)",
    re.M | re.S,
)
link_poll = """int
mi4c_port_link(char *port)
{
\tchar *const argv[] = { "/sbin/configure-mi-4c-switch", "--link-exit", port, NULL };
\tint result = _eval(argv, ">/dev/null", 1, NULL);

\tif (result == 0)
\t\treturn 1;
\tif (result == 10)
\t\treturn 0;
\treturn -1;
}

static void
dl_on_timer(void)
{
\tint is_ap_mode = dl_is_ap_mode;
\tint wan = get_wan_ether_link_direct(is_ap_mode);
\tint lan1 = mi4c_port_link("lan1");
\tint lan2 = mi4c_port_link("lan2");

\tdl_counter_total++;
\tif (wan >= 0)
\t\tdl_status_wan = wan;
\tif (lan1 == 1 || lan2 == 1 || (is_ap_mode && wan == 1))
\t\tdl_status_lan = 1;
\telse if (lan1 == 0 && lan2 == 0 && (!is_ap_mode || wan == 0))
\t\tdl_status_lan = 0;
"""
link, count = timer.subn(lambda _: link_poll, link)
if count != 1:
    raise SystemExit("Unexpected Classic Ethernet link monitor")

wan = wan_file.read_text()
wan_query = re.compile(r"^get_wan_ether_link_direct\(int is_ap_mode\)\n\{.*?^\}", re.M | re.S)
wan, count = wan_query.subn(
    lambda _: 'get_wan_ether_link_direct(int is_ap_mode)\n{\n\t(void) is_ap_mode;\n'
              '\treturn mi4c_port_link("wan");\n}', wan,
)
if count != 1 or wan.count('#include "switch.h"\n') != 1:
    raise SystemExit("Unexpected Classic WAN link query")
# Remaining WAN configuration code still uses SDK constants.
wan = wan.replace('#include "switch.h"\n', '#include "switch.h"\n#include <mtk_esw/ioctl.h>\n')
lan = lan_file.read_text()
if lan.count('#include "switch.h"\n') != 1:
    raise SystemExit("Unexpected Classic LAN switch header")
lan = lan.replace('#include "switch.h"\n', '#include "switch.h"\n#include <mtk_esw/ioctl.h>\n')
bridge = re.compile(r'^void\ninit_bridge\(int is_ap_mode\)\n\{.*?^\}', re.M | re.S)
vlan_bridge = """int
init_bridge(int is_ap_mode)
{
\tchar *lan_hwaddr = nvram_safe_get("lan_hwaddr");

\t/* The preceding switch setup has already verified the tagged uplink. */
\tif (set_interface_hwaddr(IFNAME_MAC, lan_hwaddr) ||
\t    ifconfig(IFNAME_MAC, IFUP, NULL, NULL))
\t\treturn -1;

\tif (vconfig_add_if(IFNAME_MAC, 1) || vconfig_add_if(IFNAME_MAC, 2) ||
\t    set_interface_hwaddr(IFNAME_LAN, lan_hwaddr) ||
\t    ifconfig(IFNAME_LAN, IFUP, "0.0.0.0", NULL) ||
\t    br_add_del_bridge(IFNAME_BR, 1))
\t\treturn -1;

\tbr_set_stp(IFNAME_BR, 0);
\tbr_set_fd(IFNAME_BR, 2);
\tif (set_interface_hwaddr(IFNAME_BR, lan_hwaddr) ||
\t    br_add_del_if(IFNAME_BR, IFNAME_LAN, 1))
\t\treturn -1;

\tif (is_ap_mode &&
\t    (ifconfig(IFNAME_WAN, IFUP, "0.0.0.0", NULL) ||
\t     br_add_del_if(IFNAME_BR, IFNAME_WAN, 1)))
\t\treturn -1;
\tif (ifconfig(IFNAME_BR, IFUP, NULL, NULL))
\t\treturn -1;

\tnvram_set_int_temp("reload_svc_wl", 0);
\tnvram_set_int_temp("reload_svc_rt", 0);
\treturn 0;
}"""
lan, count = bridge.subn(lambda _: vlan_bridge, lan)
if count != 1:
    raise SystemExit("Unexpected Classic LAN bridge layout")

multicast = re.compile(r'^config_bridge\(int is_ap_mode\)\n\{.*?^\}', re.M | re.S)
multicast_replace = """config_bridge(int is_ap_mode)
{
\tint use_proxy = !is_ap_mode && nvram_match("mr_enable_x", "1");
\tint snooping = nvram_get_int("ether_igmp") != 0;
\tint m2u = snooping && nvram_get_int("ether_m2u") == 1;

\tbr_set_param_int(IFNAME_BR, "multicast_router", is_ap_mode ? 0 : (use_proxy ? 2 : 1));
\tbr_set_param_int(IFNAME_BR, "multicast_querier", !use_proxy);
\tbr_set_param_int(IFNAME_BR, "multicast_query_use_ifaddr", 1);
\tbr_set_param_int(IFNAME_BR, "multicast_snooping", snooping);
\tbrport_set_m2u(IFNAME_LAN, m2u);
\tif (is_ap_mode)
\t\tbrport_set_m2u(IFNAME_WAN, m2u);
}"""
lan, count = multicast.subn(lambda _: multicast_replace, lan)
if count != 1:
    raise SystemExit("Unexpected Classic multicast bridge configuration")

cycle = "\tphy_ports_lan_power(0);\n\tsleep(1);\n\tphy_ports_lan_power(1);"
if lan.count(cycle) != 1:
    raise SystemExit("Unexpected Classic LAN port restart path")
lan = lan.replace(
    cycle,
    '\tif (eval("/sbin/configure-mi-4c-switch", "--cycle-lan", is_ap_mode ? "ap" : "router"))\n'
    '\t\tlogmessage("Mi Router 4C", "Could not cycle the LAN ports");',
)
vlan_config = re.compile(r'^switch_config_vlan\(int first_call\)\n\{.*?^\}', re.M | re.S)
vlan_replace = """switch_config_vlan(int first_call)
{
\t(void) first_call;
\tif (eval("/sbin/configure-mi-4c-switch") != 0)
\t\tlogmessage("Mi Router 4C", "Could not apply the fixed Ethernet VLANs");
}

int
phy_vlan_pvid_wan_get(void)
{
\t/* Port 1 uses VLAN 2, checked by the MT7628 switch helper at boot. */
\treturn 2;
}"""
lan, count = vlan_config.subn(lambda _: vlan_replace, lan)
if count != 1:
    raise SystemExit("Unexpected Classic VLAN configuration path")
link_config = re.compile(r'^switch_config_link\(void\)\n\{.*?^\}', re.M | re.S)
link_replace = """switch_config_link(void)
{
\tstatic const char *const sockets[] = { "wan", "lan1", "lan2" };
\tstatic char *const speeds[] = { "ether_link_wan", "ether_link_lan1", "ether_link_lan2" };
\tstatic char *const flows[] = { "ether_flow_wan", "ether_flow_lan1", "ether_flow_lan2" };
\tunsigned int i;

\tfor (i = 0; i < sizeof(sockets) / sizeof(sockets[0]); i++) {
\t\tint speed = nvram_get_int(speeds[i]);
\t\tint flow = nvram_get_int(flows[i]);
\t\tconst char *mode;

\t\tif (speed == SWAPI_LINK_SPEED_MODE_FORCE_POWER_OFF)
\t\t\tmode = "off";
\t\telse if (speed == SWAPI_LINK_SPEED_MODE_AUTO && flow == SWAPI_LINK_FLOW_CONTROL_TX_RX)
\t\t\tmode = "auto";
\t\telse {
\t\t\tlogmessage("Mi Router 4C", "Unsupported link settings for %s", sockets[i]);
\t\t\tcontinue;
\t\t}
\t\tif (eval("/sbin/configure-mi-4c-switch", "--set-port-power", (char *) sockets[i], (char *) mode))
\t\t\tlogmessage("Mi Router 4C", "Could not apply link settings for %s", sockets[i]);
\t}
}"""
lan, count = link_config.subn(lambda _: link_replace, lan)
if count != 1:
    raise SystemExit("Unexpected Classic Ethernet link configuration path")

for function, body in (
    ("switch_config_base",
     '\tupdate_ether_leds();\n'
     '\tlogmessage("Mi Router 4C", "Legacy jumbo, green Ethernet and EEE controls are unavailable");'),
    ("switch_config_storm",
     '\tlogmessage("Mi Router 4C", "Per-class storm limits are unavailable on the RT305x backend");'),
):
    pattern = re.compile(rf'^{function}\(void\)\n\{{.*?^\}}', re.M | re.S)
    lan, count = pattern.subn(lambda _: f'{function}(void)\n{{\n{body}\n}}', lan)
    if count != 1:
        raise SystemExit(f"Unexpected Classic switch configuration: {function}")

flush_call = "\tphy_clear_mac_table();\n"
if wan.count(flush_call) != 1:
    raise SystemExit("Unexpected Classic WAN switch table flush")
wan = wan.replace(flush_call, "\t/* RT305x learns MAC addresses without a userspace flush hook. */\n")

header = rc_header.read_text()
bridge_declaration = "void init_bridge(int is_ap_mode);"
if header.count(bridge_declaration) != 1:
    raise SystemExit("Unexpected Classic bridge declaration")
header = header.replace(bridge_declaration, "int init_bridge(int is_ap_mode);")
wan_declaration = 'int  get_wan_ether_link_direct(int is_ap_mode);\n'
if header.count(wan_declaration) != 1:
    raise SystemExit("Unexpected Classic WAN link declaration")
header = header.replace(wan_declaration, wan_declaration + 'int  mi4c_port_link(char *port);\n')

header_anchor = "#include <rstats.h>\n"
if boot.count(header_anchor) != 1:
    raise SystemExit("Unexpected Classic rc header layout")
boot = boot.replace(header_anchor, header_anchor + "#include <flash_mtd.h>\n")
boot_file.write_text(boot.replace(boot_anchor, boot_anchor + boot_hook))
wifi_file.write_text(wifi)
netutils_file.write_text(netutils)
link_file.write_text(link)
wan_file.write_text(wan)
rc_header.write_text(header)
lan_file.write_text(lan)
