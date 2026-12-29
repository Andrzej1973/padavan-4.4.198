#!/usr/bin/env python3
"""Show network printers on the Mi Mini Classic printer page.

    add-network-printer-inventory.py <kernel-source>                 prepare
    add-network-printer-inventory.py <kernel-source> --verify-image  check romfs

httpd gains <% mimini_lan_printers(); %>, which reads the cache written by
/usr/bin/mimini-printer-scan and starts a background refresh when the cache
is missing or older than 60 s; a page request never waits for a scan. The
printer page lists each LAN host that accepts TCP 9100, 515 or 631.
Run after add-printer-web-help.py.
"""

import argparse
from pathlib import Path

HANDLER = r'''
#if defined(CONFIG_RALINK_MT7620)
#define MIMINI_LAN_PRINTERS "/tmp/mimini-lan-printers"
/* Mi Mini: network printers from the mimini-printer-scan cache. */
static int
ej_mimini_lan_printers(int eid, webs_t wp, int argc, char **argv)
{
	FILE *fp = fopen(MIMINI_LAN_PRINTERS, "r");
	char line[128], ip[20], mac[20], ports[20];
	long scanned = 0;
	int first = 1;
	time_t now = time(NULL);

	(void)eid;
	(void)argc;
	(void)argv;
	websWrite(wp, "{\"hosts\":[");
	if (fp) {
		while (fgets(line, sizeof(line), fp)) {
			if (sscanf(line, "# scanned %ld", &scanned) == 1)
				continue;
			if (sscanf(line, "%19s %19s %19s", ip, mac, ports) != 3 ||
			    strspn(ip, "0123456789.") != strlen(ip) ||
			    strspn(mac, "0123456789abcdefABCDEF:") != strlen(mac) ||
			    strspn(ports, "0123456789,") != strlen(ports))
				continue;
			websWrite(wp, "%s[\"%s\",\"%s\",\"%s\"]", first ? "" : ",", ip, mac, ports);
			first = 0;
		}
		fclose(fp);
	}
	websWrite(wp, "],\"age\":%ld}", scanned > 0 && (long)now >= scanned ? (long)now - scanned : -1L);
	/* Refresh in the background; the page shows the previous result. */
	if (scanned <= 0 || (long)now - scanned >= 60)
		doSystem("/usr/bin/mimini-printer-scan --cache %s >/dev/null 2>&1 &", MIMINI_LAN_PRINTERS);
	return 0;
}
#endif

'''

ENTRY = '''#if defined(CONFIG_RALINK_MT7620)
	{ "mimini_lan_printers", ej_mimini_lan_printers},
#endif
'''

BLOCK = '''
                                    <div class="alert alert-info" id="mi-mini-lan-printers">
                                        <strong><#MiMini_NetPrinters_Title#></strong>
                                        <p><#MiMini_NetPrinters_Help#></p>
                                        <table class="table table-condensed" id="mi-mini-lan-printers-table">
                                            <thead><tr><th>IPv4</th><th>MAC</th><th><#MiMini_NetPrinters_Ports#></th></tr></thead>
                                            <tbody></tbody>
                                        </table>
                                        <p id="mi-mini-lan-printers-state" role="status"></p>
                                        <button type="button" class="btn" onclick="location.reload();"><#MiMini_NetPrinters_Refresh#></button>
                                    </div>
                                    <script>
                                    (function(){
                                        var data = <% mimini_lan_printers(); %>;
                                        var body = document.querySelector("#mi-mini-lan-printers-table tbody");
                                        var state = document.getElementById("mi-mini-lan-printers-state");
                                        var names = {"9100": "RAW 9100", "515": "LPR 515", "631": "IPP 631"};
                                        data.hosts.forEach(function(host){
                                            var row = body.insertRow(-1);
                                            row.insertCell(-1).textContent = host[0];
                                            row.insertCell(-1).textContent = host[1];
                                            row.insertCell(-1).textContent = host[2].split(",").map(function(p){ return names[p] || p; }).join(", ");
                                        });
                                        if (data.age < 0)
                                            state.textContent = "<#MiMini_NetPrinters_Scanning#>";
                                        else if (!data.hosts.length)
                                            state.textContent = "<#MiMini_NetPrinters_None#>";
                                        else
                                            state.textContent = "<#MiMini_NetPrinters_Age#> " + data.age + " s";
                                    })();
                                    </script>
'''

LABELS = {
    "EN.footer": ("Network printers on the LAN", "LAN devices that accept print jobs on TCP 9100 (RAW), 515 (LPR) or 631 (IPP). The list comes from devices the router has seen recently; refresh after a printer is switched on. Use the address with the manufacturer's driver.", "Ports", "Refresh", "Scanning the LAN; refresh in a few seconds.", "No network printers found.", "Scanned"),
    "UK.dict": ("Мережеві принтери в LAN", "Пристрої LAN, що приймають друк на TCP 9100 (RAW), 515 (LPR) або 631 (IPP). Список складається з пристроїв, які роутер нещодавно бачив; оновіть його після ввімкнення принтера. Використайте адресу з драйвером виробника.", "Порти", "Оновити", "Сканування LAN; оновіть за кілька секунд.", "Мережевих принтерів не знайдено.", "Скановано"),
    "RU.dict": ("Сетевые принтеры в LAN", "Устройства LAN, принимающие печать на TCP 9100 (RAW), 515 (LPR) или 631 (IPP). Список составляется из устройств, которые роутер недавно видел; обновите его после включения принтера. Используйте адрес с драйвером производителя.", "Порты", "Обновить", "Сканирование LAN; обновите через несколько секунд.", "Сетевых принтеров не найдено.", "Просканировано"),
}
KEYS = ("Title", "Help", "Ports", "Refresh", "Scanning", "None", "Age")


def prepare(root):
    user = root / "trunk/user"
    web = user / "httpd/web_ex.c"
    text = web.read_text(encoding="utf-8")
    anchor = "struct ej_handler ej_handlers[] =\n{\n"
    if text.count(anchor) != 1 or "ej_mimini_lan_printers" in text:
        raise SystemExit("unexpected httpd handler table")
    text = text.replace(anchor, HANDLER.lstrip("\n") + anchor + ENTRY, 1)
    web.write_text(text, encoding="utf-8")
    page = user / "www/n56u_ribbon_fixed/Advanced_Printer_others.asp"
    html = page.read_text(encoding="utf-8")
    end = '<p><a href="https://www.asus.com/event/network/Printer_Server/" target="_blank" rel="noopener noreferrer">ASUS Printer Setup Utility</a></p>\n                                    </div>\n'
    if html.count(end) != 1 or 'id="mi-mini-lan-printers"' in html:
        raise SystemExit("run add-printer-web-help.py first; unexpected printer page")
    page.write_text(html.replace(end, end + BLOCK, 1), encoding="utf-8")
    for name, labels in LABELS.items():
        path = user / "www/dict" / name
        with path.open("a", encoding="utf-8") as dictionary:
            for key, label in zip(KEYS, labels):
                dictionary.write(f"MiMini_NetPrinters_{key}={label}\n")
    print("Network printer inventory added to the Classic printer page")


def verify_image(root):
    romfs = root / "trunk/romfs"
    errors = []
    page = (romfs / "www/Advanced_Printer_others.asp").read_text(encoding="utf-8", errors="ignore")
    for marker in ('id="mi-mini-lan-printers"', "<% mimini_lan_printers(); %>", "<#MiMini_NetPrinters_Title#>"):
        if marker not in page:
            errors.append("printer page lacks " + marker)
    httpd = (romfs / "usr/sbin/httpd").read_bytes()
    for marker in (b"mimini_lan_printers", b"/usr/bin/mimini-printer-scan --cache"):
        if marker not in httpd:
            errors.append("httpd lacks " + marker.decode())
    scanner = romfs / "usr/bin/mimini-printer-scan"
    if not scanner.is_file() or not scanner.stat().st_mode & 0o111 or scanner.read_bytes()[:4] != b"\x7fELF":
        errors.append("usr/bin/mimini-printer-scan missing or not an executable ELF")
    for name in ("EN.dict", "UK.dict", "RU.dict"):
        content = (romfs / "www" / name).read_text(encoding="utf-8", errors="ignore")
        for key in KEYS:
            if f"\nMiMini_NetPrinters_{key}=" not in content:
                errors.append(f"{name} lacks MiMini_NetPrinters_{key}")
    if errors:
        raise SystemExit("\n".join("FAIL " + e for e in errors))
    print("PASS Mi Mini network printer inventory in the image")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", type=Path)
    parser.add_argument("--verify-image", action="store_true")
    args = parser.parse_args()
    (verify_image if args.verify_image else prepare)(args.source)


if __name__ == "__main__":
    main()
