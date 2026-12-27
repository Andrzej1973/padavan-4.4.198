#!/usr/bin/env python3
"""Add one capability-gated, localized service navigation to supported pages.

The navigation is only a set of direct links. Existing ASP forms, apply handlers
and service lifecycles remain owned by their existing pages.
"""
import argparse
import html
from pathlib import Path
import re

CATALOG = "Advanced_Services_Catalog.asp"
MARKER = 'id="wr_services_nav"'
KEYS = {
    "WRServicesNav": ("Router services", "Служби маршрутизатора", "Службы маршрутизатора"),
    "WRServicesNavCatalog": ("Service catalog", "Каталог служб", "Каталог служб"),
    "WRServicesNavDNS": ("DNS", "DNS", "DNS"),
    "WRServicesNavVPN": ("VPN", "VPN", "VPN"),
    "WRServicesNavProxy": ("Proxy", "Проксі", "Прокси"),
    "WRServicesNavAccess": ("Access", "Доступ", "Доступ"),
    "WRServicesNavDiagnostics": ("Diagnostics", "Діагностика", "Диагностика"),
    "WRServicesNavIPSet": ("IPSet", "IPSet", "IPSet"),
    "WRServicesNavSystem": ("System", "Система", "Система"),
    "WRServicesNavBack": ("← Services", "← Служби", "← Службы"),
    "WRServicesNavStubby": ("Stubby / DNS-over-TLS", "Stubby / DNS-over-TLS", "Stubby / DNS-over-TLS"),
    "WRServicesNavDoH": ("DNS-over-HTTPS", "DNS-over-HTTPS", "DNS-over-HTTPS"),
    "WRServicesNavVPNServer": ("VPN server", "VPN-сервер", "VPN-сервер"),
    "WRServicesNavVPNServerTab": ("VPN server (WireGuard, AmneziaWG)", "VPN-сервер (WireGuard, AmneziaWG)", "VPN-сервер (WireGuard, AmneziaWG)"),
    "WRServicesNavVPNClient": ("VPN client", "VPN-клієнт", "VPN-клиент"),
    "WRServicesNavTunnels": ("Tunneling services", "Служби тунелювання", "Службы туннелирования"),
    "WRServicesNavWGServer": ('WireGuard server', 'Сервер WireGuard', 'Сервер WireGuard'),
    "WRServicesNavAWGServer": ('AmneziaWG server', 'Сервер AmneziaWG', 'Сервер AmneziaWG'),
    "WRServicesNavWGClient": ('WireGuard client', 'Клієнт WireGuard', 'Клиент WireGuard'),
    "WRServicesNavAWGClient": ('AmneziaWG client', 'Клієнт AmneziaWG', 'Клиент AmneziaWG'),
    "WRServicesNavStatus": ("Status", "Стан", "Состояние"),
    "WRServicesNavZeroTier": ("ZeroTier", "ZeroTier", "ZeroTier"),
    "WRServicesNavEoIP": ("EoIP", "EoIP", "EoIP"),
    "WRServicesNavShadowsocks": ("Shadowsocks", "Shadowsocks", "Shadowsocks"),
    "WRServicesNavPrivoxy": ("Privoxy", "Privoxy", "Privoxy"),
    "WRServicesNavZapret2": ("Zapret2", "Zapret2", "Zapret2"),
    "WRServicesNavWPAD": ("WPAD / PAC", "WPAD / PAC", "WPAD / PAC"),
    "WRServicesNavHTTP": ("HTTP / HTTPS", "HTTP / HTTPS", "HTTP / HTTPS"),
    "WRServicesNavSSH": ("SSH", "SSH", "SSH"),
    "WRServicesNavTelnet": ("Telnet", "Telnet", "Telnet"),
    "WRServicesNavIperf": ("iPerf3", "iPerf3", "iPerf3"),
    "WRServicesNavCron": ("Cron", "Cron", "Cron"),
    "WRServicesNavWatchdog": ("Watchdog", "Watchdog", "Watchdog"),
    "WRServicesNavKMS": ("KMS activation", "Активація KMS", "Активация KMS"),
    "WRServicesNavDiscovery": ("LLTD discovery", "Виявлення LLTD", "Обнаружение LLTD"),
    "WRServicesNavASUSDiscovery": ("ASUS Info Discovery", "Виявлення ASUS Info", "Обнаружение ASUS Info"),
}
VPN_TAB_LABELS = {
    "EN": "VPN client (WireGuard / AmneziaWG)",
    "UK": "VPN-клієнт (WireGuard / AmneziaWG)",
    "RU": "VPN-клиент (WireGuard / AmneziaWG)",
}

# The same word in every language.
LITERALS = {"WRServicesNavHTTPOnly": "HTTP"}

# A capability names a selector: "!" means not selected, "|" any of them and "&" all of them.
GROUPS = (
    ("WRServicesNavDNS", (("WRServicesNavStubby", "Advanced_Services_DoT.asp", "CONFIG_FIRMWARE_INCLUDE_STUBBY"),
                           ("WRServicesNavDoH", "Advanced_Services_DoH.asp", "CONFIG_FIRMWARE_INCLUDE_DOH"))),
    ("WRServicesNavVPN", (("WRServicesNavVPNServer", "vpnsrv.asp", "CONFIG_FIRMWARE_INCLUDE_WIREGUARD"),
                           ("WRServicesNavVPNClient", "vpncli.asp", "CONFIG_FIRMWARE_INCLUDE_WIREGUARD"),
                           ("WRServicesNavZeroTier", "Advanced_zerotier.asp", "CONFIG_FIRMWARE_INCLUDE_ZEROTIER"),
                           ("WRServicesNavEoIP", "Advanced_Services_EoIP.asp", "CONFIG_FIRMWARE_INCLUDE_EOIP"))),
    ("WRServicesNavProxy", (("WRServicesNavShadowsocks", "Shadowsocks.asp", "CONFIG_FIRMWARE_INCLUDE_SHADOWSOCKS|CONFIG_FIRMWARE_INCLUDE_SSLOCAL|CONFIG_FIRMWARE_INCLUDE_SSREDIR"),
                              ("WRServicesNavPrivoxy", "Advanced_Services_Privoxy.asp", "CONFIG_FIRMWARE_INCLUDE_PRIVOXY"),
                              ("WRServicesNavZapret2", "Advanced_Services_Zapret2.asp", "CONFIG_FIRMWARE_INCLUDE_ZAPRET2"),
                              ("WRServicesNavWPAD", "Advanced_DHCP_Content.asp#row_wpad", "CONFIG_FIRMWARE_INCLUDE_WPAD"))),
    ("WRServicesNavAccess", (("WRServicesNavHTTP", "Advanced_Services_Content.asp#row_http_proto", "CONFIG_FIRMWARE_INCLUDE_HTTPS"),
                               ("WRServicesNavHTTPOnly", "Advanced_Services_Content.asp#row_http_lport", "!CONFIG_FIRMWARE_INCLUDE_HTTPS"),
                               ("WRServicesNavSSH", "Advanced_Services_Content.asp#row_sshd", "CONFIG_FIRMWARE_INCLUDE_DROPBEAR|CONFIG_FIRMWARE_INCLUDE_OPENSSH"),
                               ("WRServicesNavTelnet", "Advanced_Services_Content.asp#telnetd_on_of", None))),
    ("WRServicesNavDiagnostics", (("WRServicesNavIperf", "Advanced_Services_Content.asp#row_iperf3", "CONFIG_FIRMWARE_INCLUDE_IPERF3"),)),
    ("WRServicesNavSystem", (("WRServicesNavIPSet", "Advanced_Services_IPSet.asp", "CONFIG_FIRMWARE_INCLUDE_IPSET&CONFIG_FIRMWARE_INCLUDE_CURL"),
                               ("WRServicesNavCron", "Advanced_Services_Content.asp#crond_enable_on_of", None),
                               ("WRServicesNavWatchdog", "Advanced_Services_Content.asp#watchdog_cpu_on_of", None),
                               ("WRServicesNavKMS", "Advanced_Services_Content.asp#vlmcsd_enable_on_of", "CONFIG_FIRMWARE_INCLUDE_VLMCSD"),
                               ("WRServicesNavDiscovery", "Advanced_Services_Content.asp#lltd_enable_on_of", None),
                               ("WRServicesNavASUSDiscovery", "Advanced_Services_Content.asp#adsc_enable_on_of", None))),
)


def parse_config(text: str) -> set[str]:
    """Return active assignments only; commented selectors are disabled."""
    return {
        line.strip()
        for line in text.splitlines()
        if line.strip() and not line.lstrip().startswith("#") and "=" in line
    }


def read_config(path: Path) -> set[str]:
    return parse_config(path.read_text(encoding="utf-8"))


def enabled(config: set[str], capability: str | None) -> bool:
    if capability is None:
        return True
    if capability.startswith("!"):
        return not enabled(config, capability[1:])
    return all(any(f"{item}=y" in config for item in group.split("|")) for group in capability.split("&"))


def service_excluded(label_key: str, excluded_services: set[str]) -> bool:
    return label_key == "WRServicesNavWatchdog" and "watchdog_cpu" in excluded_services


def page_path(www: Path, route: str) -> Path:
    return www / route.split("#", 1)[0]


SERVICE_TABS = (
    ("WRServicesNavDoH", "Advanced_Services_DoH.asp", "CONFIG_FIRMWARE_INCLUDE_DOH"),
    ("WRServicesNavStubby", "Advanced_Services_DoT.asp", "CONFIG_FIRMWARE_INCLUDE_STUBBY"),
    ("WRServicesNavPrivoxy", "Advanced_Services_Privoxy.asp", "CONFIG_FIRMWARE_INCLUDE_PRIVOXY"),
    ("WRServicesNavZapret2", "Advanced_Services_Zapret2.asp", "CONFIG_FIRMWARE_INCLUDE_ZAPRET2"),
)


def service_tabs(config: set[str], current: str) -> str:
    if current != "Advanced_Services_Content.asp" and current not in {route for _, route, _ in SERVICE_TABS}:
        return ""
    items = []
    for label, route, capability in (("WRServicesNavCatalog", CATALOG, None), *SERVICE_TABS):
        if not enabled(config, capability):
            continue
        selected = route == current
        item_class = ' class="active"' if selected else ""
        current_page = ' aria-current="page"' if selected else ""
        items.append(f'<li{item_class}><a href="/{route}"{current_page}><#{label}#></a></li>')
    return '<ul class="nav nav-tabs wr-service-tabs">' + "".join(items) + '</ul>'


def rendered_groups(www: Path, config: set[str], excluded_services: set[str] | None = None) -> str:
    excluded_services = excluded_services or set()
    split = split_tunnels(www, config)
    chunks = []
    for heading, entries in GROUPS:
        links = []
        for label_key, route, capability in entries:
            if service_excluded(label_key, excluded_services):
                continue
            if not enabled(config, capability):
                continue
            target = page_path(www, route)
            if not target.is_file():
                if enabled(config, capability):
                    raise SystemExit(f"Enabled service route is missing: {route}")
                continue
            if split:
                route = VPN_PICKERS.get(route, route)
            label = LITERALS.get(label_key, f"<#{label_key}#>")
            links.append(f'<a class="btn btn-mini btn-primary wr-service-link" href="/{html.escape(route, quote=True)}">{label}</a>')
        if links:
            link_class = "wr-service-links"
            if heading == "WRServicesNavDNS":
                link_class += " wr-service-links-stacked"
            chunks.append(
                f'<div class="wr-service-group"><strong><#{heading}#></strong>'
                f'<div class="{link_class}">{"".join(links)}</div></div>'
            )
    if not chunks:
        raise SystemExit("No supported services were found for the unified navigation")
    return (
        f'<nav {MARKER} aria-label="<#WRServicesNav#>" class="well wr-service-nav">'
        + "".join(chunks) + "</nav>"
    )


def inject(path: Path, nav: str, tabs: str = "") -> None:
    text = path.read_text(encoding="utf-8")
    if MARKER in text or 'class="nav nav-tabs wr-service-tabs"' in text:
        raise SystemExit(f"Unified service navigation was already inserted: {path.name}")
    anchor = '<div id="TopBanner"></div>'
    if text.count(anchor) != 1 or text.count("</head>") != 1 or text.count("</body>") != 1:
        raise SystemExit(f"Unexpected service-page structure: {path.name}")
    if path.name == "Advanced_zerotier.asp":
        text = re.sub(r'(<h2 class="box_head round_top">)[^<]*(?:<#menu5_32#>)?[^<]*(</h2>)',
                      r'\g<1><#WRServicesNavTunnels#>\g<2>', text, count=1)
        text = text.replace("<#menu5_32_1#>", "<#WRServicesNavZeroTier#>")
        text = text.replace("<#menu5_32#></title>", "<#WRServicesNavTunnels#></title>")
        text = text.replace("<#running_status#>", "<#WRServicesNavStatus#>")
    css = '''
<style>
.wr-service-nav { display:grid; grid-template-columns:fit-content(31%) fit-content(34%) minmax(0,1fr); align-items:start; gap:4px 8px; margin:4px 0 6px; padding:5px; }
.wr-service-group { display:grid; grid-template-columns:auto minmax(0,1fr); align-items:start; gap:4px; min-width:0; padding:2px 5px; }
.wr-service-group strong { padding-top:2px; }
.wr-service-links { display:flex; flex-wrap:wrap; align-items:flex-start; gap:3px 4px; min-width:0; }
.wr-service-links-stacked { flex-direction:column; flex-wrap:nowrap; }
.wr-service-link { display:inline-block; max-width:100%; box-sizing:border-box; padding:2px 5px; line-height:1.35; overflow-wrap:anywhere; }
td.wr-service-status-panel { border-radius:4px; padding:10px !important; }
.wr-service-status-panel:not(td) { box-sizing:border-box; margin:6px 0; padding:10px; border-radius:4px; }
.wr-service-status-panel:not(td) .help-block { margin:6px 0 0; }
@media (max-width: 760px) { .wr-service-nav { grid-template-columns:repeat(2,minmax(0,1fr)); } }
@media (max-width: 520px) { .wr-service-nav { grid-template-columns:minmax(0,1fr); } }
</style>
'''
    script = '''
<script type="text/javascript">
(function(){
  var here = window.location.pathname + window.location.hash;
  var links = document.querySelectorAll('#wr_services_nav a');
  for (var i = 0; i < links.length; i++) {
    if (links[i].pathname + links[i].hash === here) {
      links[i].setAttribute('aria-current', 'page');
      if ((' ' + links[i].className + ' ').indexOf(' btn-primary ') < 0) links[i].className += ' btn-primary';
      break;
    }
  }
  var statuses = document.querySelectorAll('[role="status"]');
  for (var j = 0; j < statuses.length; j++) {
    var node = statuses[j], cell = node.parentNode;
    while (cell && cell.tagName && cell.tagName.toLowerCase() !== 'td') cell = cell.parentNode;
    if (cell) cell.className += (cell.className ? ' ' : '') + 'alert alert-info wr-service-status-panel';
    else {
      var ancestor = node.parentNode, alreadyGrouped = false;
      while (ancestor && ancestor.tagName) {
        if (/(^|\\s)wr-service-status-panel(\\s|$)/.test(ancestor.className || '')) { alreadyGrouped = true; break; }
        ancestor = ancestor.parentNode;
      }
      if (alreadyGrouped) continue;
      var parent = node.parentNode, panel = document.createElement('div');
      panel.className = 'alert alert-info wr-service-status-panel';
      parent.insertBefore(panel, node);
      panel.appendChild(node);
      var next = panel.nextSibling;
      while (next) {
        var tag = next.nodeType === 1 ? next.tagName.toLowerCase() : '';
        var help = tag === 'p' && /(^|\\s)help-block(\\s|$)/.test(next.className || '');
        var small = tag === 'small';
        var button = tag === 'button';
        if (next.nodeType === 3 && !next.nodeValue.trim()) {
          var whitespace = next; next = next.nextSibling; panel.appendChild(whitespace); continue;
        }
        if (help || small || button) {
          var grouped = next; next = next.nextSibling; panel.appendChild(grouped); continue;
        }
        break;
      }
    }
  }
})();
</script>
'''
    if path.name == CATALOG:
        slot = '<div id="wr_service_catalog"></div>'
        if text.count(slot) != 1:
            raise SystemExit("Classic service catalog slot is missing")
        text = text.replace(slot, nav, 1)
    if tabs:
        tab_slot = '<div id="tabMenu" class="submenuBlock"></div>'
        if text.count(tab_slot) != 1:
            raise SystemExit(f"Classic tab menu anchor changed: {path.name}")
        text = text.replace(tab_slot, tab_slot + "\n" + tabs, 1)
    text = text.replace("</head>", css + "</head>", 1)
    text = text.replace("</body>", script + "</body>", 1)
    path.write_text(text, encoding="utf-8", newline="\n")


def prepare_legacy_vpn_tabs(www: Path, config: set[str]) -> None:
    """Point the inherited WireGuard tab to the actual WG/AWG profile UI."""
    zerotier = www / "Advanced_zerotier.asp"
    legacy = www / "Advanced_wireguard.asp"
    if not (www / "help_b.js").is_file():
        stale_script = '<script type="text/javascript" src="/help_b.js"></script>'
        for path in (zerotier, legacy):
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8")
            if stale_script in text:
                path.write_text(text.replace(stale_script + "\n", ""), encoding="utf-8", newline="\n")
    if not enabled(config, "CONFIG_FIRMWARE_INCLUDE_WIREGUARD"):
        return
    old = '<a href="Advanced_wireguard.asp"><#menu5_35_1#></a>'
    new = '<a href="/vpncli.asp"><#menu5_35_1#></a>'
    server_tab = '<li><a href="/vpnsrv.asp"><#WRServicesNavVPNServerTab#></a></li>'
    for path in (zerotier, legacy):
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        if text.count(old) != 1:
            raise SystemExit(f"Legacy VPN tab anchor changed in {path.name}")
        text = text.replace(old, new, 1)
        if path == zerotier:
            client_tab = r'<li id="wilink" style="display:none">\s*' + re.escape(new) + r"\s*</li>"
            text, count = re.subn(client_tab, lambda _: server_tab + "<li>" + new + "</li>", text, count=1)
            if count != 1:
                raise SystemExit("ZeroTier VPN client tab anchor changed")
            text = re.sub(r"(?m)^\s*showhide_div\('wilink', found_app_wireguard\(\)\);[^\S\n]*\n", "\n", text)
            path.write_text(text, encoding="utf-8", newline="\n")
            continue
        if path.name == "Advanced_wireguard.asp":
            active_tab = re.compile(r'<li class="active">(\s*' + re.escape(new) + r')')
            text, count = active_tab.subn(r'<li>\1', text, count=1)
            if count != 1:
                raise SystemExit("Legacy WireGuard active-tab anchor changed")
        text, count = re.subn(re.escape(new) + r"\s*</li>", lambda match: match[0] + server_tab, text, count=1)
        if count != 1:
            raise SystemExit(f"VPN server tab anchor changed in {path.name}")
        path.write_text(text, encoding="utf-8", newline="\n")


TUNNEL_PAGES = (
    ("Advanced_zerotier.asp", "WRServicesNavZeroTier"),
    ("wireguard-server.asp", "WRServicesNavWGServer"),
    ("amneziawg-server.asp", "WRServicesNavAWGServer"),
    ("wireguard-client.asp", "WRServicesNavWGClient"),
    ("amneziawg-client.asp", "WRServicesNavAWGClient"),
)
VPN_PICKERS = {"vpnsrv.asp": "vpn-servers.asp", "vpncli.asp": "vpn-clients.asp"}


def tunnel_pages(config: set[str]) -> tuple[tuple[str, str], ...]:
    return TUNNEL_PAGES if enabled(config, "CONFIG_FIRMWARE_INCLUDE_ZEROTIER") else TUNNEL_PAGES[1:]


def split_tunnels(www: Path, config: set[str]) -> bool:
    return all(enabled(config, "CONFIG_FIRMWARE_INCLUDE_" + name)
               for name in ("WIREGUARD", "AMNEZIAWG")) and (
        'id="wg2_server_panel"' in (www / "vpnsrv.asp").read_text(encoding="utf-8")
    )


def tunnel_tabs(current: str, pages: tuple[tuple[str, str], ...]) -> str:
    items = []
    for name, label in pages:
        active = ' class="active"' if name == current else ""
        aria = ' aria-current="page"' if name == current else ""
        items.append(f'<li{active}><a href="/{name}"{aria}><#{label}#></a></li>')
    return '<ul class="nav nav-tabs wr-tunnel-tabs">' + "".join(items) + '</ul>'


def isolate_client_profiles(text: str) -> str:
    settings = '<div class="round_bottom">'
    profiles = '<div id="wr_vpn_profiles" class="well"'
    if text.count(settings) != 1 or text.count(profiles) != 1:
        raise SystemExit("VPN client content panel anchors changed")
    text = text.replace(settings, settings + '<div id="wr_vpn_client_settings">', 1)
    text = text.replace(profiles, '</div><div id="wr_vpn_profiles" hidden class="well"', 1)
    script = """<style>
#wr_vpn_client_settings[hidden], #wr_vpn_profiles[hidden],
#wr_vpn_observation[hidden], #wr_vpn_client_settings #wr_vpn_observation { display:none!important; }
</style>
<script>
(function(){
    var settings=document.getElementById('wr_vpn_client_settings');
    var profiles=document.getElementById('wr_vpn_profiles');
    var status=document.getElementById('wr_vpn_observation');
    status.hidden=true;
    settings.parentNode.insertBefore(status, profiles);
    function selectSection(){
        var hash=location.hash;
        var active=hash==='#wr_vpn_profiles'||hash==='#wr_vpn_observation'?hash:'#tbl_vpnc_config';
        settings.hidden=active!=='#tbl_vpnc_config';
        profiles.hidden=active!=='#wr_vpn_profiles';
        status.hidden=active!=='#wr_vpn_observation';
        document.querySelectorAll('.wr-vpn-client-sections a').forEach(function(link){
            var selected=link.getAttribute('href')===active;
            link.parentNode.classList.toggle('active', selected);
            if(selected)link.setAttribute('aria-current','location');
            else link.removeAttribute('aria-current');
        });
    }
    window.addEventListener('hashchange',selectSection);
    selectSection();
})();
</script>
"""
    return text.replace("</body>", script + "</body>", 1)


def section_menu(entries: tuple[tuple[str, str], ...]) -> str:
    return '<ul class="nav nav-tabs">' + ''.join(
        f'<li><a href="#{fragment}"><#{label}#></a></li>'
        for fragment, label in entries
    ) + '</ul>'


def prepare_zerotier_tabs(www: Path, pages: tuple[tuple[str, str], ...]) -> None:
    zero = www / "Advanced_zerotier.asp"
    text = zero.read_text(encoding="utf-8")
    text, count = re.subn(
        r'<ul\b[^>]*>(?:(?!</ul>).)*WRServicesNavVPNServerTab(?:(?!</ul>).)*</ul>',
        lambda _: tunnel_tabs(zero.name, pages), text, count=1, flags=re.S,
    )
    if count != 1:
        raise SystemExit("ZeroTier tunnel tab anchor changed")
    status = 'id="zerotier_state_info"'
    settings = 'id="zerotier_enable_on_of"'
    if text.count(status) != 1 or text.count(settings) != 1:
        raise SystemExit("ZeroTier section anchors changed")
    text = text.replace(tunnel_tabs(zero.name, pages), tunnel_tabs(zero.name, pages) + section_menu((
        ("zerotier_enable_on_of", "Settings"), ("zerotier_state_info", "WRServicesNavStatus"),
    )), 1)
    zero.write_text(text, encoding="utf-8")


def prepare_split_tunnels(www: Path, config: set[str]) -> None:
    pages = tunnel_pages(config)
    if pages is TUNNEL_PAGES:
        prepare_zerotier_tabs(www, pages)
    for route, label in TUNNEL_PAGES[1:]:
        server = route.endswith("-server.asp")
        source = "vpnsrv.asp" if server else "vpncli.asp"
        text = (www / source).read_text(encoding="utf-8")
        anchor = '<div id="tabMenu"></div>'
        if text.count(anchor) != 1:
            raise SystemExit(f"Unexpected tunnel menu anchor: {source}")
        text = text.replace(anchor, anchor + tunnel_tabs(route, pages), 1)
        text = text.replace(source, route)
        text = re.sub(r'(<h2 class="box_head round_top">).*?(</h2>)',
                      lambda m: m[1] + f"<#{label}#>" + m[2], text, count=1, flags=re.S)
        awg = route.startswith("amneziawg")
        if server and not awg:
            css = ".round_bottom > :not(#wg2_server_panel){display:none!important}"
        else:
            prefix = "vpns" if server else "vpnc"
            protocol = "amneziawg" if awg else "wireguard"
            # The dedicated form has one valid type even before its first Apply.
            # Remove the legacy unset-selection guard only from this copy.
            unset_selection = (
                f'\tif ("<% nvram_get_x("", "{prefix}_type"); %>" != "3")\n'
                f'\t\tdocument.form.{prefix}_type.selectedIndex = -1;'
            )
            if text.count(unset_selection) != 1:
                raise SystemExit(f"Legacy VPN type initialization changed: {source}")
            text = text.replace(unset_selection, "", 1)
            css = '#wg2_server_panel{display:none!important}'
            if server:
                # Submit the fixed protocol and existing AWG values with Apply,
                # without exposing the inherited protocol/advanced settings row.
                row = r'(<tr>)(\s*<th width="50%"><#VPNS_Type#></th>\s*<td>\s*<select[^>]*id="vpns_type")'
                text, count = re.subn(row, r'<tr class="wr-awg-inherited-settings">\2', text)
                if count != 1:
                    raise SystemExit("AmneziaWG inherited settings row changed")
                css += '.wr-awg-inherited-settings{display:none!important}'
                text = text.replace('<p class="help-block"><#WRVPNExplicitType#></p>', '')

            if not server:
                row = r'(<tr>)(\s*<th width="50%"><#VPNC_Type#></th>\s*<td>\s*<select[^>]*id="vpnc_type")'
                text, count = re.subn(row, r'<tr class="wr-fixed-client-protocol">\2', text)
                if count != 1:
                    raise SystemExit("Dedicated VPN client protocol row changed")
                css += ('.wr-fixed-client-protocol{display:none!important}'
                        '#row_vpnc_wg input{max-width:100%;box-sizing:border-box}'
                        '#row_vpnc_wg th,#row_vpnc_wg td{vertical-align:middle}')
            if not server and not awg:
                css += '#tbl_vpnc_amnezia{display:none!important}'
            if not server:
                peer = '<th><#VPNC_Peer#></th>'
                start = text.index('id="row_vpnc_wg"')
                end = text.index('</table>', start)
                first = text[start:end]
                if first.count(peer) != 1:
                    raise SystemExit("VPN client endpoint row changed")
                first = first.replace(peer,
                    '<th colspan="2" style="background-color:#E3E3E3"><#VPNC_VPNS#></th>'
                    '</tr><tr>' + peer, 1)
                text = text[:start] + first + text[end:]
            for selector, value in ((prefix + "_type", "3"),
                                    (prefix + "_wg_protocol", protocol),
                                    ("wr_vpn_create_protocol", protocol)):
                attrs = r'(?:<#.*?#>|<%.*?%>|[^>])*?'
                pattern = rf'(<select\b{attrs}id="{selector}"{attrs}>)(.*?)(</select>)'
                def pin_option(match):
                    option = re.search(rf'<option value="{value}".*?</option>', match[2], re.S)
                    if not option:
                        raise SystemExit(f"Missing {value} option in {selector}")
                    title = re.sub(r'<%.*?%>', '', option[0], flags=re.S).split(">", 1)[1]
                    return match[1] + f'<option value="{value}" selected>' + title + match[3]
                text = re.sub(pattern, pin_option, text, count=1, flags=re.S)
        if not server:
            sections = (
                ("tbl_vpnc_config", "Settings"),
                ("wr_vpn_profiles", "WRVPN_PROFILES_TITLE"),
                ("wr_vpn_observation", "WRServicesNavStatus"),
            )
            for fragment, _ in sections:
                if text.count(f'id="{fragment}"') != 1:
                    raise SystemExit(f"VPN client section anchor changed: {fragment}")
            menu = section_menu(sections).replace('class="nav nav-tabs"',
                                                   'class="nav nav-tabs wr-vpn-client-sections"', 1)
            text = text.replace(tunnel_tabs(route, pages), tunnel_tabs(route, pages) + menu, 1)
            text = isolate_client_profiles(text)
            for old, new in (
                ('<% wr_vpn_profile_rows(); %>', f'<% wr_vpn_profile_rows("0", "{protocol}"); %>'),
                ("output: 'wr_vpn_profile_rows', arg0: page",
                 f"output: 'wr_vpn_profile_rows', arg0: page, arg1: '{protocol}'"),
            ):
                if text.count(old) != 1:
                    raise SystemExit(f"Profile list anchor changed: {source}")
                text = text.replace(old, new)
        text = text.replace("</head>", "<style>" + css + "</style></head>", 1)
        (www / route).write_text(text, encoding="utf-8")
    catalog = (www / CATALOG).read_text(encoding="utf-8")
    for source, picker in VPN_PICKERS.items():
        server = source == "vpnsrv.asp"
        role = "-server.asp" if server else "-client.asp"
        label = "WRServicesNavVPNServer" if server else "WRServicesNavVPNClient"
        choices = " ".join(
            f'<a class="btn btn-primary" href="/{route}"><#{title}#></a>'
            for route, title in TUNNEL_PAGES if route.endswith(role)
        )
        panel = (f'<nav class="well" aria-label="<#{label}#>"><h3><#{label}#></h3>'
                 f'<p>{choices}</p><a href="/{CATALOG}"><#WRServicesNavCatalog#></a></nav>')
        (www / picker).write_text(re.sub(r'<nav id="wr_services_nav"[^>]*>.*?</nav>',
                                       lambda _: panel, catalog, count=1, flags=re.S), encoding="utf-8")
    state = www / "state.js"
    text = state.read_text(encoding="utf-8")
    text = text.replace('"vpnsrv.asp"', '"vpn-servers.asp"').replace('"vpncli.asp"', '"vpn-clients.asp"')
    anchor = '$("subMenu").innerHTML = menu2_code;'
    if text.count(anchor) != 1:
        raise SystemExit("Classic sidebar anchor changed")
    if pages is TUNNEL_PAGES:
        redirect = r"""if (found_app_zerotier())
        menu2_code = menu2_code.replace(/href="(?:Advanced_wireguard|Advanced_ddnsto|Advanced_aliddns)\.asp"/, 'href="Advanced_zerotier.asp"');
    """
    else:
        redirect = r"""if (found_app_wireguard())
        menu2_code = menu2_code.replace(/href="Advanced_wireguard\.asp"/, 'href="wireguard-server.asp"');
    """
    text = text.replace(anchor, redirect + anchor, 1)
    state.write_text(text, encoding="utf-8")


def legacy_vpn_tab_contract_error(name: str, text: str) -> str | None:
    """Ensure inherited VPN tabs lead to the protocol-selecting profile page."""
    old = '<a href="Advanced_wireguard.asp"><#menu5_35_1#></a>'
    expected = '<a href="/vpncli.asp"><#menu5_35_1#></a>'
    if old in text:
        return "legacy tab still targets the single-protocol form"
    if name == "Advanced_zerotier.asp" and f"<li>{expected}</li>" not in text:
        return "visible VPN client tab is missing"
    if expected not in text:
        return "protocol-selecting profile link is missing"
    if '<a href="/vpnsrv.asp"><#WRServicesNavVPNServerTab#></a>' not in text:
        return "VPN server tab is missing"
    if name == "Advanced_wireguard.asp" and re.search(
        r'<li class="active">\s*' + re.escape(expected), text
    ):
        return "retired single-protocol form is incorrectly marked as the selected tab"
    return None


def legacy_vpn_label_contract_error(dictionary: str, language: str) -> str | None:
    """Require one localized VPN tab value, matching httpd's first-match lookup."""
    expected = VPN_TAB_LABELS[language]
    values = [
        line.split("=", 1)[1]
        for line in dictionary.splitlines()
        if line.startswith("menu5_35_1=")
    ]
    if not values:
        return "menu5_35_1 translation is missing"
    if len(values) != 1:
        return f"menu5_35_1 has {len(values)} entries; expected exactly one"
    if values[0] != expected:
        return f"menu5_35_1 resolves to {values[0]!r}, expected {expected!r}"
    return None


def upsert_single_dictionary_entry(lines: list[str], key: str, value: str) -> list[str]:
    """Set one first-match dictionary value and remove duplicate definitions."""
    prefix = key + "="
    matches = [index for index, line in enumerate(lines) if line.startswith(prefix)]
    entry = prefix + value
    if not matches:
        return [*lines, entry]
    first = matches[0]
    return [
        entry if index == first else line
        for index, line in enumerate(lines)
        if not line.startswith(prefix) or index == first
    ]


def status_panel_contract_error(text: str) -> str | None:
    """Return a missing runtime/style marker for service status panels."""
    if 'role="status"' not in text:
        return None
    required = (
        "document.querySelectorAll('[role=\"status\"]')",
        "wr-service-status-panel",
        "panel.appendChild(node)",
        ".wr-service-status-panel:not(td)",
        "td.wr-service-status-panel",
    )
    return next((marker for marker in required if marker not in text), None)


def verify(www: Path, config: set[str], *, image: bool = False,
           excluded_services: set[str] | None = None) -> None:
    excluded_services = excluded_services or set()
    nav = rendered_groups(www, config, excluded_services)
    pages = [CATALOG, "Advanced_Services_Content.asp", "Advanced_Services_DoT.asp",
                 "Advanced_Services_DoH.asp", "Advanced_Services_Privoxy.asp", "Advanced_Services_Zapret2.asp",
                 "vpncli.asp", "vpnsrv.asp", "Advanced_zerotier.asp", "Advanced_Services_EoIP.asp",
                 "Shadowsocks.asp", "Advanced_DHCP_Content.asp"]
    if enabled(config, "CONFIG_FIRMWARE_INCLUDE_WIREGUARD"):
        pages.append("Advanced_wireguard.asp")
    for name in pages:
        if not (www / name).is_file():
            if name == CATALOG:
                raise SystemExit("Classic service catalog is missing")
            continue
        text = (www / name).read_text(encoding="utf-8")
        tabs = service_tabs(config, name)
        nav_html = ""
        if tabs:
            if MARKER in text or text.count(tabs) != 1:
                raise SystemExit(f"Expected one service tab row and no top shortcut in {name}")
        elif name == CATALOG:
            if MARKER not in text or 'aria-label="<#WRServicesNav#>"' not in text:
                raise SystemExit(f"Unified navigation absent from {name}")
            marker_at = text.index(MARKER)
            nav_begin = text.rfind("<nav ", 0, marker_at)
            if nav_begin < 0 or "<" in text[nav_begin + len("<nav "):marker_at]:
                raise SystemExit(f"Unified navigation opening tag is invalid in {name}")
            nav_end = text.index("</nav>", nav_begin)
            nav_html = text[nav_begin:nav_end + len("</nav>")]
            if nav_html != nav:
                raise SystemExit(
                    f"Service navigation in {name} does not exactly match active build capabilities"
                )
        elif MARKER in text:
            raise SystemExit(f"Unexpected top catalog shortcut in {name}")
        if image and name in {"Advanced_zerotier.asp", "Advanced_wireguard.asp"}:
            if 'src="/help_b.js"' in text and not (www / "help_b.js").is_file():
                raise SystemExit(f"Missing help_b.js referenced by {name}")
        if status_panel_contract_error(text):
            raise SystemExit(f"Service status blue-panel grouping or styles absent from {name}")
        if enabled(config, "CONFIG_FIRMWARE_INCLUDE_WIREGUARD") and name in {
            "Advanced_zerotier.asp", "Advanced_wireguard.asp"
        }:
            error = (None if name == "Advanced_zerotier.asp" and split_tunnels(www, config)
                     else legacy_vpn_tab_contract_error(name, text))
            if error:
                raise SystemExit(f"Legacy VPN submenu contract failed in {name}: {error}")
        if name == "Advanced_Services_Content.asp":
            legacy_links = ("stubby_settings_link", "privoxy_settings_link", "doh_settings_link")
            if any(link_id in text for link_id in legacy_links):
                raise SystemExit("Legacy DNS/Privoxy links remain outside the unified navigation")
        if name == CATALOG:
            if "grid-template-columns:fit-content(31%) fit-content(34%) minmax(0,1fr)" not in text:
                raise SystemExit("Unified service navigation is missing its two-row desktop grid")
        if name == CATALOG:
            if enabled(config, "CONFIG_FIRMWARE_INCLUDE_WPAD"):
                expected = 'href="/Advanced_DHCP_Content.asp#row_wpad"><#WRServicesNavWPAD#></a>'
                if expected not in nav_html:
                    raise SystemExit("WPAD / PAC navigation must target the actual DHCP editor row")
            expected_service_routes = [
                ("WRServicesNavCron", "Advanced_Services_Content.asp#crond_enable_on_of"),
                ("WRServicesNavDiscovery", "Advanced_Services_Content.asp#lltd_enable_on_of"),
                ("WRServicesNavASUSDiscovery", "Advanced_Services_Content.asp#adsc_enable_on_of"),
                ("WRServicesNavTelnet", "Advanced_Services_Content.asp#telnetd_on_of"),
            ]
            if "watchdog_cpu" not in excluded_services:
                expected_service_routes.append(
                    ("WRServicesNavWatchdog", "Advanced_Services_Content.asp#watchdog_cpu_on_of")
                )
            for label_key, route in expected_service_routes:
                expected = f'href="/{route}"><#{label_key}#></a>'
                if expected not in nav_html:
                    raise SystemExit(f"{label_key} does not navigate to its service control")
            kms_link = 'href="/Advanced_Services_Content.asp#vlmcsd_enable_on_of"><#WRServicesNavKMS#></a>'
            if (kms_link in nav_html) != enabled(config, "CONFIG_FIRMWARE_INCLUDE_VLMCSD"):
                raise SystemExit("KMS navigation does not match its build selector")
        for match in re.finditer(r'href="/([^"#]+)(?:#([^"]*))?"', nav_html + tabs):
            route, fragment = match.groups()
            target = www / route
            if not target.is_file():
                raise SystemExit(f"Navigation links to a missing route in {name}: {route}")
            if fragment:
                target_text = target.read_text(encoding="utf-8")
                anchor = re.compile(r'''\b(?:id|name)\s*=\s*(["'])''' + re.escape(fragment) + r'''\1''')
                if not anchor.search(target_text):
                    raise SystemExit(f"Navigation links to a missing anchor in {name}: {route}#{fragment}")
    if split_tunnels(www, config):
        for route, _ in tunnel_pages(config):
            text = (www / route).read_text(encoding="utf-8")
            if text.count(tunnel_tabs(route, tunnel_pages(config))) != 1:
                raise SystemExit(f"Missing split tunnel tabs: {route}")
        if image:
            clients = (www / "device-map/clients.asp").read_text(encoding="utf-8")
            required = ("appendTunnelClients(table1);", "/wr_devices.json",
                        " WG2PeerEndpoints ", "/vpn_clients.asp")
            if any(clients.count(marker) != 1 for marker in required):
                raise SystemExit("Classic Network Map is missing an IoT or VPN client integration")
    for key in KEYS:
        for lang in ("EN.footer", "UK.dict", "RU.dict"):
            # EN.footer is a source fragment; the image build concatenates it
            # with EN.header into EN.dict before packing ROMFS.
            image_name = "EN.dict" if lang == "EN.footer" else lang
            dictionary = www / image_name if image else www / "dict" / lang
            if not dictionary.is_file() or not any(line.startswith(key + "=") for line in dictionary.read_text(encoding="utf-8").splitlines()):
                raise SystemExit(f"Missing {key} translation in {lang}")
    if enabled(config, "CONFIG_FIRMWARE_INCLUDE_WIREGUARD"):
        for language in ("EN", "UK", "RU"):
            dictionary = (www / f"{language}.dict").read_text(encoding="utf-8")
            error = legacy_vpn_label_contract_error(dictionary, language)
            if error:
                raise SystemExit(f"Legacy VPN tab label failed in {language}.dict: {error}")
    print("PASS unified service navigation routes, pages, and EN/UK/RU labels")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path, help="Padavan source tree or extracted ROMFS tree")
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--verify-image", action="store_true")
    parser.add_argument("--exclude-service", action="append", default=[],
                        choices=("watchdog_cpu",),
                        help="omit a board-unsupported control from navigation")
    args = parser.parse_args()
    config = read_config(args.config)
    www = args.source / ("www" if args.verify_image else "trunk/user/www/n56u_ribbon_fixed")
    if not www.is_dir():
        raise SystemExit(f"Web root not found: {www}")
    if args.verify_image:
        verify(www, config, image=True, excluded_services=set(args.exclude_service))
        return
    nav = rendered_groups(www, config, set(args.exclude_service))
    prepare_legacy_vpn_tabs(www, config)
    pages = [CATALOG, "Advanced_Services_Content.asp"]
    for _, entries in GROUPS:
        for _, route, capability in entries:
            if not enabled(config, capability):
                continue
            name = route.split("#", 1)[0]
            if name not in pages and (www / name).is_file():
                pages.append(name)
    if enabled(config, "CONFIG_FIRMWARE_INCLUDE_WIREGUARD") and (www / "Advanced_wireguard.asp").is_file():
        pages.append("Advanced_wireguard.asp")
    catalog = www / CATALOG
    if catalog.exists():
        raise SystemExit(f"Service catalog already exists: {catalog}")
    catalog.write_bytes(Path(__file__).with_name(CATALOG).read_bytes())
    for name in pages:
        inject(www / name, nav, service_tabs(config, name))
    if split_tunnels(www, config):
        prepare_split_tunnels(www, config)
        page = www / "device-map/clients.asp"
        contents = page.read_text(encoding="utf-8")
        anchor = 'table2.style.display = hasBlocked ? "inline" : "none";'
        if contents.count(anchor) != 1:
            raise SystemExit("Classic client table anchor changed")
        contents = contents.replace(anchor, """appendTunnelClients(table1);
	"""+anchor, 1)
        anchor = "function show_clients(){"
        if contents.count(anchor) != 1:
            raise SystemExit("Classic client renderer anchor changed")
        contents = contents.replace(anchor, r"""
var tunnelClientGeneration = 0;
function appendTunnelClients(table) {
    var generation = ++tunnelClientGeneration;
    var now = Math.floor(Date.now() / 1000);
    function endpointIP(value) {
        if (typeof value !== 'string') return '';
        var ipv6 = /^\[([a-fA-F0-9:.]+)\]:\d{1,5}$/.exec(value);
        if (ipv6) return ipv6[1];
        var ipv4 = /^(\d{1,3}(?:\.\d{1,3}){3}):\d{1,5}$/.exec(value);
        return ipv4 && ipv4[1].split('.').every(function (part) { return Number(part) <= 255; }) ? ipv4[1] : '';
    }
    function add(label, address, stamp, endpoint) {
        if (generation !== tunnelClientGeneration || !/^[0-9]{1,12}$/.test(String(stamp)) ||
            Number(stamp) <= 0 || Number(stamp) > now || now - Number(stamp) > 300 ||
            typeof address !== 'string' || !/^\d{1,3}(?:\.\d{1,3}){3}\/32$/.test(address)) return;
        var ip = address.slice(0, -3);
        if (ip.split('.').some(function (part) { return Number(part) > 255; })) return;
        appendRow(label, ip, endpointIP(endpoint));
    }
    function appendRow(label, ip, peerAddress) {
        if (generation !== tunnelClientGeneration) return;
        var empty = table.querySelector('.wr-map-empty');
        if (empty) empty.parentNode.removeChild(empty);
        var row = table.insertRow(-1);
        for (var i = 0; i < 6; i++) row.insertCell(-1);
        row.cells[0].textContent = label;
        row.cells[2].textContent = ip;
        row.cells[3].textContent = peerAddress;
    }
    function read(action) {
        return $j.ajax({url:'/apply.cgi', type:'POST', dataType:'text', timeout:4000,
            data:{action_mode:action}});
    }
    function fields(value) {
        if (typeof value !== 'string' || value.indexOf('ok\n') !== 0) return [];
        return value.slice(3).trim().split('\n').map(function (row) { return row.split('\t'); });
    }
    $j.ajax({url:'/vpn_clients.asp', dataType:'text', timeout:4000}).done(function (value) {
        var peers;
        try { peers = JSON.parse(value.trim().replace(/;$/, '')); } catch (error) { return; }
        if (Array.isArray(peers)) peers.forEach(function (peer) {
            if (Array.isArray(peer)) add('AmneziaWG', peer[0], peer[3], peer[1]);
        });
    });
    $j.ajax({url:'/wr_devices.json', dataType:'json', cache:false, timeout:4000}).done(function (snapshot) {
        if (!snapshot || snapshot.cacheState !== 'current' || !Array.isArray(snapshot.devices)) return;
        var displayed = Object.create(null);
        snapshot.devices.forEach(function (device) {
            if (!device || device.networkRole !== 'iot' || device.presence !== 'associated' ||
                !/^(?:[0-9a-f]{2}:){5}[0-9a-f]{2}$/i.test(device.mac) ||
                typeof device.ip !== 'string' || displayed[device.mac]) return;
            displayed[device.mac] = true;
            appendRow('IoT (2.4 GHz)', device.ip, device.mac);
        });
    });
    read(' ListWG2Peers ').done(function (value) {
        var peers = fields(value);
        if (!peers.some(function (pair) { return pair.length === 2; })) return;
        read(' WG2PeerHandshakes ').done(function (reply) {
            var stamps = Object.create(null);
            fields(reply).forEach(function (pair) {
                if (pair.length === 2) stamps[pair[0]] = pair[1];
            });
            function render(reply) {
                var endpoints = Object.create(null);
                fields(reply).forEach(function (pair) {
                    if (pair.length === 2) endpoints[pair[0]] = pair[1];
                });
                peers.forEach(function (pair) {
                    if (pair.length === 2) add('WireGuard', pair[0], stamps[pair[1]], endpoints[pair[1]]);
                });
            }
            read(' WG2PeerEndpoints ').done(render).fail(function () { render(''); });
        });
    });
}
"""+anchor, 1)
        anchor = '$j("#Clients_table tbody").append(NDRow);'
        if contents.count(anchor) != 1:
            raise SystemExit("Classic client empty row anchor changed")
        contents = contents.replace(anchor, '$j("#Clients_table tbody").append($j(NDRow).addClass("wr-map-empty"));', 1)
        page.write_text(contents, encoding="utf-8")

    dictionary_root = args.source / "trunk/user/www/dict"
    translations = {
        "EN.footer": 0,
        "UK.dict": 1,
        "RU.dict": 2,
    }
    for filename, language_index in translations.items():
        path = dictionary_root / filename
        content = path.read_text(encoding="utf-8")
        if any(line.split("=", 1)[0] in KEYS for line in content.splitlines() if "=" in line):
            raise SystemExit(f"Unified navigation translations already exist in {filename}")
        content = content.rstrip("\n") + "\n" + "\n".join(f"{key}={values[language_index]}" for key, values in KEYS.items()) + "\n"
        path.write_text(content, encoding="utf-8", newline="\n")
    # The inherited submenu label was misspelled "WIREGUAED" and linked to
    # the retired single-tunnel form. Keep the existing menu key, but make the
    # destination and label describe the full protocol-selecting profile UI.
    vpn_tab = {
        "EN.footer": VPN_TAB_LABELS["EN"],
        "UK.dict": VPN_TAB_LABELS["UK"],
        "RU.dict": VPN_TAB_LABELS["RU"],
    }
    for filename, value in vpn_tab.items():
        path = dictionary_root / filename
        lines = path.read_text(encoding="utf-8").splitlines()
        lines = upsert_single_dictionary_entry(lines, "menu5_35_1", value)
        labels = {
            "menu5_16": ("Shadowsocks", "Shadowsocks", "Shadowsocks"),
            "menu5_2_6": ("Wake on LAN", "Пробудження через LAN", "Пробуждение по LAN"),
            "menu5_7_9": ("FRP log", "Журнал FRP", "Журнал FRP"),
            "menu5_25_1": ("FRP", "FRP", "FRP"),
            "menu5_35": ("WireGuard", "WireGuard", "WireGuard"),
            "menu5_23_1": ("AliDDNS", "AliDDNS", "AliDDNS"),
            "menu5_32_1": ("ZeroTier", "ZeroTier", "ZeroTier"),
            "menu5_34_1": ("DDNSTO", "DDNSTO", "DDNSTO"),
        }
        for key, values in labels.items():
            lines = upsert_single_dictionary_entry(lines, key, values[translations[filename]])
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("Prepared unified, capability-gated service navigation on " + ", ".join(pages))


if __name__ == "__main__":
    main()
