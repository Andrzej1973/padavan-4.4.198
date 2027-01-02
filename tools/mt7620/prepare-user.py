#!/usr/bin/env python3
"""Adapt the rc, httpd and Classic sources of a WR1200JS tree to an MT7620 board.

    prepare-user.py <sdk> <product>

Run it after the WR1200JS recipe and the board binding. The services stay those
of WR1200JS. This changes what the hardware does differently:
- the WAN socket moves through swconfig (mimini-switch-stage), not /dev/mtk_esw;
- the router can take its Internet from Wi-Fi: manual or automatic uplink band;
- options that the MT7620 drivers do not have leave the pages and the backend;
- a USB printer also prints through LPR, and the LAN printers are listed.
"""
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/recipient"))
from registry import board

PORT = ROOT / ".internal/firmware/overlay/padavan-4.4/candidates/mi-mini"
PAGES = "www/n56u_ribbon_fixed"

ROLE = '''
/*
 * The LAN and WAN sockets are VLANs that swconfig owns. A wireless uplink and
 * the access point mode turn every socket into LAN.
 */
static void
mt7620_switch_role(int is_ap_mode)
{
	const char *mode = nvram_safe_get("wan_src_phy");

	if (is_ap_mode || (nvram_match("mimini_repeater", "1") && get_apcli_wisp_ifname() != NULL))
		mode = "repeater";
	else if (strcmp(mode, "1") != 0 && strcmp(mode, "2") != 0)
		mode = "0";

	if (eval("/usr/bin/mimini-switch-stage", "--set", (char *)mode) != 0)
		logmessage("switch", "could not configure the Ethernet sockets for mode %s", mode);
}
'''
BOOT_ROLE = '''	/* No IPTV port, tagged WAN or hardware NAT here. Values of another firmware or
	 * the shared defaults would cut the Internet or hide the WAN traffic counters. */
	static const char *const absent[] = { "vlan_filter", "wan_stb_x", "hw_nat_mode" };
	unsigned int setting;

	for (setting = 0; setting < sizeof(absent) / sizeof(absent[0]); setting++) {
		if (nvram_get_int((char *)absent[setting]) != 0)
			nvram_set((char *)absent[setting], "0");
	}
	mt7620_switch_role(is_ap_mode);
'''
BOOT_SERVICES = '''#if defined(USE_USB_SUPPORT)
	/* A printer found by the early mdev scan may not emit another event. */
	restart_usb_printer_spoolers();
#endif
	/* Automatic Wi-Fi uplink: mimini-uplink picks the WISP band WAN uses. */
	if (!is_ap_mode && nvram_match("mimini_repeater", "1") &&
	    (nvram_match("mimini_uplink_band", "auto5") ||
	     nvram_match("mimini_uplink_band", "auto2"))) {
		char *uplink = get_apcli_wisp_ifname();

		if (uplink)
			doSystem("/usr/bin/mimini-uplink run %s %s &",
				 nvram_match("mimini_uplink_band", "auto2") ? "2" : "5",
				 strcmp(uplink, IFNAME_5G_APCLI) == 0 ? "5" : "2");
	}
'''
UPLINK = '''<tr id="mimini_uplink_settings">
                                            <th><#MiMini_Uplink#></th>
                                            <td>
                                                <select name="mimini_repeater" class="input" aria-label="<#MiMini_Uplink#>">
                                                    <option value="0" <% nvram_match_x("", "mimini_repeater", "0", "selected"); %>>Ethernet</option>
                                                    <option value="1" <% nvram_match_x("", "mimini_repeater", "1", "selected"); %>>Wi-Fi</option>
                                                </select>
                                                <select name="mimini_uplink_band" class="input" aria-label="<#MiMini_Uplink_Band#>">
                                                    <option value="2" <% nvram_match_x("", "mimini_uplink_band", "2", "selected"); %>>2.4 GHz</option>
                                                    <option value="5" <% nvram_match_x("", "mimini_uplink_band", "5", "selected"); %>>5 GHz</option>
                                                    <option value="auto5" <% nvram_match_x("", "mimini_uplink_band", "auto5", "selected"); %>><#MiMini_Uplink_Auto5#></option>
                                                    <option value="auto2" <% nvram_match_x("", "mimini_uplink_band", "auto2", "selected"); %>><#MiMini_Uplink_Auto2#></option>
                                                </select>
                                                <div><#MiMini_Uplink_Help#></div>
                                            </td>
                                        </tr>
                                        '''
# A board with one radio has one band for the uplink and nothing to choose automatically.
SECOND_BAND_OPTIONS = re.compile(r'(?m)^ *<option value="(?:5|auto5|auto2)" <% nvram_match_x\("", "mimini_uplink_band".*\n')
SINGLE_HELP = {
    "EN.footer": "Configure WISP on the 2.4 GHz band. Click Apply, then Commit in the top bar and reboot.",
    "UK.dict": "Налаштуйте профіль підключення на діапазоні 2,4 ГГц у режимі WISP. Натисніть «Застосувати», потім «Записати» у верхній панелі й перезавантажте роутер.",
    "RU.dict": "Настройте профиль подключения на диапазоне 2,4 ГГц в режиме WISP. Нажмите «Применить», затем «Записать» на верхней панели и перезагрузите роутер.",
}
LABELS = ("Uplink", "Uplink_Band", "Uplink_Help", "Uplink_Auto5", "Uplink_Auto2")
TEXTS = {
    "EN.footer": ("Internet uplink", "Wi-Fi connection band", "Configure WISP on the selected Wi-Fi band; for automatic selection configure WISP on both bands. Automatic mode switches to the other band when the current one loses its connection or gateway, and returns to the preferred band once it is stable. Click Apply, then Commit in the top bar and reboot.", "Automatic, 5 GHz preferred", "Automatic, 2.4 GHz preferred"),
    "UK.dict": ("Підключення до інтернету", "Діапазон підключення Wi-Fi", "Для Wi-Fi налаштуйте профіль підключення на вибраному діапазоні в режимі WISP; для автоматичного вибору — на обох діапазонах. В автоматичному режимі роутер переходить на інший діапазон, коли поточний втрачає з'єднання або шлюз, і повертається на пріоритетний, коли той стабільний. Натисніть «Застосувати», потім «Записати» у верхній панелі й перезавантажте роутер.", "Автоматично, пріоритет 5 ГГц", "Автоматично, пріоритет 2,4 ГГц"),
    "RU.dict": ("Подключение к интернету", "Диапазон подключения Wi-Fi", "Для Wi-Fi настройте профиль подключения на выбранном диапазоне в режиме WISP; для автоматического выбора — на обоих диапазонах. В автоматическом режиме роутер переходит на другой диапазон, когда текущий теряет соединение или шлюз, и возвращается на приоритетный, когда тот стабилен. Нажмите «Применить», затем «Записать» на верхней панели и перезагрузите роутер.", "Автоматически, приоритет 5 ГГц", "Автоматически, приоритет 2,4 ГГц"),
}
QUEUE_NAME = '''int get_queue_name(char *input)
{
	char *separator = strchr(input, ' ');

	if (separator)
		*separator = 0;
	return 0;
}'''
DEVICE_ERROR = '''			if (fd_print < 0) {
				send_ack_packet(talk, errno == EBUSY ? ACK_RETRY : ACK_FAIL);
				return 0;
			}
'''


def edit(path, *changes):
    """Replace each fragment, which must occur exactly once."""
    source = path.read_text(encoding="utf-8")
    for before, after in changes:
        if source.count(before) != 1:
            raise SystemExit(f"Expected one {before[:70]!r} in {path.name}, found {source.count(before)}")
        source = source.replace(before, after)
    path.write_text(source, encoding="utf-8", newline="\n")


def between(source, start, end, after=0):
    begin = source.index(start, after)
    return source[begin:source.index(end, begin)]


def switch(user, sockets=3):
    path = user / "rc/net_lan.c"
    source = path.read_text(encoding="utf-8")
    header = "\nvoid\ninit_bridge(int is_ap_mode)\n"
    boot = between(source, "\tif (!is_ap_mode)\n", "\n#if BOARD_RAM_SIZE", source.index("init_bridge(int is_ap_mode)"))
    body = between(source, "{\n\tint bridge_mode, bwan_isolation", "\n}\n", source.index("\nswitch_config_vlan(int first_call)\n"))
    if boot.count("switch_config_vlan(1);") != 1 or body.count("phy_wan_port_x_set(") != 1:
        raise SystemExit("Unexpected switch initialization in net_lan.c")
    role = ROLE
    if sockets > 3:
        role = ROLE.replace('strcmp(mode, "1") != 0 && strcmp(mode, "2") != 0',
                            f"(mode[0] < '1' || mode[0] > '{sockets - 1}' || mode[1])")
    edit(path, (header, role + header), (boot, BOOT_ROLE),
         (body, "{\n\t(void)first_call;\n\tmt7620_switch_role(get_ap_mode());"),
         # The WAN VLAN keeps its number when the socket moves, so always reconnect.
         ("#if !defined (USE_GMAC2_TO_GPHY) && !defined (USE_GMAC2_TO_GSW)\n\tint pvid_wan = phy_vlan_pvid_wan_get();\n#endif\n\n", ""),
         ("#if !defined (USE_GMAC2_TO_GPHY) && !defined (USE_GMAC2_TO_GSW)\n\tif (phy_vlan_pvid_wan_get() != pvid_wan)\n#endif\n\t\tfull_restart_wan();",
          "\tfull_restart_wan();"))


def uplink(user, single=False):
    subprocess.run([sys.executable, "-B", str(PORT / "check-mimini-apcli-policy.py"), str(user / "rc/net_wifi.c")], check=True)
    result = user / "rc/net_wifi.c.new"
    subprocess.run([sys.executable, "-B", str(PORT / "prepare-mimini-apcli-policy.py"),
                    str(user / "rc/net_wifi.c"), str(result)], check=True)
    result.replace(user / "rc/net_wifi.c")
    if single:
        edit(user / "rc/net_wifi.c", ("return is_5g ? IFNAME_5G_APCLI : IFNAME_2G_APCLI;",
                                      "return is_5g ? NULL : IFNAME_2G_APCLI;"))
    anchor = "\tstart_services_once(is_ap_mode);\n"
    services = BOOT_SERVICES
    settings = UPLINK
    if single:
        services = BOOT_SERVICES[:BOOT_SERVICES.index("\t/* Automatic Wi-Fi uplink:")]
        settings, count = SECOND_BAND_OPTIONS.subn("", UPLINK)
        if count != 3:
            raise SystemExit("Unexpected uplink band list")
    edit(user / "rc/rc.c", (anchor, anchor + services))
    stb = '<tr>\n                                            <th><a class="help_tooltip" href="javascript:void(0);" onmouseover="openTooltip(this,7,22);"><#Layer3Forwarding_x_STB_itemname#>'
    vlan = '<tr>\n                                            <th width="50%"><#WAN_FilterVLAN#>'
    edit(user / PAGES / "Advanced_WAN_Content.asp",
         ('<tr id="wan_src_phy">', settings + '<tr id="wan_src_phy">'),
         ('\t\tshowhide_div("wan_src_phy", 1);\n',
          '\t\tshowhide_div("wan_src_phy", 1);\n\t\tif (mimini_wireless)\n\t\t\tshowhide_div("wan_src_phy", 0);\n'),
         ('showhide_div("wr_wan_socket_help", wr_wan_socket_supported);',
          'showhide_div("wr_wan_socket_help", wr_wan_socket_supported && !mimini_wireless);'),
         ("function change_stb_port_and_vlan(){\n",
          'var mimini_wireless = \'<% nvram_match_x("", "mimini_repeater", "1", "1"); %>\' == "1";\n'
          "function change_stb_port_and_vlan(){\n"),
         # The page reads these fields, so the unsupported rows stay hidden.
         *((row, row.replace("<tr>", '<tr style="display:none">')) for row in (stb, vlan)))
    for name, labels in TEXTS.items():
        if single:
            labels = (*labels[:2], SINGLE_HELP[name])
        with (user / "www/dict" / name).open("a", encoding="utf-8", newline="\n") as dictionary:
            for key, label in zip(LABELS, labels):
                dictionary.write(f"\nMiMini_{key}={label}")
            dictionary.write("\n")


def load(name):
    spec = importlib.util.spec_from_file_location("board_preparation", ROOT / "tools" / name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def drop_unsupported(user, single=False):
    """Remove what these drivers cannot do from the build flags, the pages and the backend."""
    edit(user / "shared/cflags.mk", ("CFLAGS += -DUSE_HW_NAT\n", ""), ("CFLAGS += -DUSE_IPV6_HW_NAT\n", ""))
    path = user / "httpd/variables.c"
    source = path.read_text(encoding="utf-8")
    for key in (r"wan_stb_\w+", r"vlan_(?:filter|(?:vid|pri|tag)_\w+)", "hw_nat_mode", "ether_jumbo"):
        source, count = re.subn(r'(?m)^[ \t]*\{"' + key + r'", "", NULL, \w+\},[ \t]*\n', "", source)
        if not count:
            raise SystemExit(f"httpd has no {key} setting")
    path.write_text(source, encoding="utf-8", newline="\n")
    socket = '{"wan_src_phy", "", NULL, EVM_RESTART_SWITCH_VLAN},'
    edit(path, (socket, socket + '\n\t\t\t{"mimini_repeater", "", NULL, FALSE},'
                '\n\t\t\t{"mimini_uplink_band", "", NULL, FALSE},'))
    edit(user / PAGES / "Advanced_Switch_Content.asp",
         ("if (switch_type == 10 || switch_type == 11)\n\t\tshowhide_div(\"row_ether_jumbo\", 0);",
          "if (switch_type >= 10)\n\t\tshowhide_div(\"row_ether_jumbo\", 0);"))
    snooping = '                                                    <option value="2" <% nvram_match_x("", "ether_m2u", "2", "selected"); %>>HW IGMP/MLD snooping (*)</option>\n'
    edit(user / PAGES / "Advanced_IPTV_Content.asp", (snooping, ""))
    subprocess.run([sys.executable, "-B", str(PORT / "hide-unsupported-2g-roaming.py"), str(user.parents[1])], check=True)


    if single:
        return
    # The steering profile guard names one board; both radios are the same on every MT7620 board.
    edit(user / "rc/ralink.c", ("#elif !defined(BOARD_MIMINI) && ", "#elif !defined(CONFIG_RALINK_MT7620) && "))


def printing(user):
    sdk = str(user.parents[1])
    for script in ("add-printer-web-help.py", "add-network-printer-inventory.py"):
        subprocess.run([sys.executable, "-B", str(PORT / script), sdk], check=True)
    subprocess.run([sys.executable, "-B", str(PORT / "restrict-print-ports.py"), str(user / "rc/firewall_ex.c")], check=True)
    path = user / "LPRng/src/common/lpd.c"
    source = path.read_text(encoding="utf-8")
    parser = between(source, "int get_queue_name(char *input)\n{", "\n}") + "\n}"
    if "strcpy(QueueName_got, input);" not in parser or "//by pass queue Name Check" not in parser:
        raise SystemExit("Unexpected Padavan LPR queue parser")
    edit(path, (parser, QUEUE_NAME))
    path = user / "LPRng/src/common/lpd_dispatch.c"
    source = path.read_text(encoding="utf-8")
    failure = between(source, "\t\t\tif((fd_print <= 0) ||(fd_print == NULL))", "\t\t\tReceive_job( talk, input );")
    if "device open error" not in failure:
        raise SystemExit("Unexpected LPR device-open error path")
    edit(path, (failure, DEVICE_ERROR))
    if "#include <errno.h>" not in source:
        path.write_text("#include <errno.h>\n" + path.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")


def main():
    user, target = Path(sys.argv[1]).resolve() / "trunk/user", board(sys.argv[2])
    single = target["radio_5g"] == "none"
    switch(user, len(target["ports"]))
    uplink(user, single)
    drop_unsupported(user, single)
    printing(user)
    if single:
        # The same changes as on the MT7628 board with one radio.
        mt7628 = load("mt7628/prepare-user.py")
        mt7628.single_radio(user)
        mt7628.no_steering(user)
        print("PASS: MT7620 user space with one radio prepared on the WR1200JS services")
        return
    # Both radios speak the MT7612E steering protocol.
    edit(user / "wr-band-steering/Makefile",
         ("include package.mk\n", "CPPFLAGS += -DWR_BAND_2G_PROTOCOL=WR_MT76X2\ninclude package.mk\n"))
    print("PASS: MT7620 user space prepared on the WR1200JS services")


if __name__ == "__main__":
    main()
