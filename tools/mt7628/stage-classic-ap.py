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
boot = boot.replace(bridge_anchor, switch_hook + bridge_anchor)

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

header_anchor = "#include <rstats.h>\n"
if boot.count(header_anchor) != 1:
    raise SystemExit("Unexpected Classic rc header layout")
boot = boot.replace(header_anchor, header_anchor + "#include <flash_mtd.h>\n")
boot_file.write_text(boot.replace(boot_anchor, boot_anchor + boot_hook))
wifi_file.write_text(wifi)
netutils_file.write_text(netutils)
