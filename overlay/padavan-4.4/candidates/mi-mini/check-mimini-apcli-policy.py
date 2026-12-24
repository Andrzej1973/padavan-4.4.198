#!/usr/bin/env python3
"""Compile the Mi Mini WISP selection from the pinned RC with NVRAM stubs.

Usage: check-mimini-apcli-policy.py <pinned trunk/user/rc/net_wifi.c>

Applies prepare-mimini-apcli-policy.py, extracts the Mi Mini helpers and
get_apcli_wisp_ifname(), and checks which APCLI interface WAN gets in
router, manual and automatic Wi-Fi uplink modes. Needs gcc on the host.
"""

import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("policy", HERE / "prepare-mimini-apcli-policy.py")
policy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(policy)

STUBS = r"""
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define IFNAME_2G_APCLI "apcli0"
#define IFNAME_5G_APCLI "apclii0"
#define NULL_IF "-"
static const char *keys[16], *values[16];
static int nkeys, ap_mode, radio[2] = {1, 1}, mode[2] = {3, 3}, wisp[2] = {1, 1};
static const char *ssid[2] = {"up24", "up5"};
static void set(const char *k, const char *v) {
    int i;
    for (i = 0; i < nkeys; ++i) if (!strcmp(keys[i], k)) { values[i] = v; return; }
    keys[nkeys] = k; values[nkeys++] = v;
}
static int nvram_match(const char *k, const char *v) {
    int i;
    for (i = 0; i < nkeys; ++i) if (!strcmp(keys[i], k)) return values[i] && !strcmp(values[i], v);
    return !*v;
}
static int get_ap_mode(void) { return ap_mode; }
static int is_apcli_wisp_rt(void) { return wisp[0]; }
static int is_apcli_wisp_wl(void) { return wisp[1]; }
static int get_enabled_radio_rt(void) { return radio[0]; }
static int get_enabled_radio_wl(void) { return radio[1]; }
static int get_mode_radio_rt(void) { return mode[0]; }
static int get_mode_radio_wl(void) { return mode[1]; }
static char *nvram_wlan_get(int is_5g, const char *k) { (void)k; return (char *)ssid[is_5g]; }
#define wr_radio_wlan_get nvram_wlan_get  /* the WR1200JS recipe reads through this name */
#define BOARD_HAS_5G_RADIO 1
"""

TESTS = r"""
static const char *wan(void) { const char *i = get_apcli_wisp_ifname(); return i ? i : NULL_IF; }
int main(void) {
    /* Router mode (stock): 2.4 GHz WISP first. */
    assert(!strcmp(wan(), "apcli0"));
    set("mimini_repeater", "0");
    assert(!strcmp(wan(), "-"));            /* Ethernet uplink: no WISP */
    set("mimini_repeater", "1");
    set("mimini_uplink_band", "");
    assert(!strcmp(wan(), "-"));            /* no band chosen */
    set("mimini_uplink_band", "5");
    assert(!strcmp(wan(), "apclii0"));      /* manual 5 GHz, both profiles set */
    set("mimini_uplink_band", "2");
    assert(!strcmp(wan(), "apcli0"));
    ssid[0] = "";
    assert(!strcmp(wan(), "-"));            /* manual never falls back */
    ssid[0] = "up24";
    set("mimini_uplink_band", "auto5");
    assert(!strcmp(wan(), "apclii0"));      /* automatic starts on the preferred band */
    set("mimini_uplink_band", "auto2");
    assert(!strcmp(wan(), "apcli0"));
    set("mimini_uplink_active", "5");
    assert(!strcmp(wan(), "apclii0"));      /* the daemon's choice wins */
    set("mimini_uplink_active", "2");
    set("mimini_uplink_band", "auto5");
    assert(!strcmp(wan(), "apcli0"));
    radio[0] = 0;
    assert(!strcmp(wan(), "apclii0"));      /* automatic falls back to the configured band */
    radio[0] = 1;
    wisp[1] = 0;
    set("mimini_uplink_active", "5");
    assert(!strcmp(wan(), "apcli0"));
    wisp[1] = 1;
    assert(mimini_apcli_selected(0) && mimini_apcli_selected(1));
    set("mimini_uplink_band", "5");
    assert(!mimini_apcli_selected(0) && mimini_apcli_selected(1));
    ap_mode = 1;
    assert(!mimini_apcli_selected(1) && !strcmp(wan(), "-"));
    puts("PASS Mi Mini WISP selection: router, Ethernet, manual and automatic uplink");
    return 0;
}
"""


def extract(source):
    start = source.index("static int\nmimini_uplink_auto(void)")
    body = source.index("char *\nget_apcli_wisp_ifname(void)", start)
    end = source.index("\n}\n", source.index("return NULL;", body)) + 3
    return source[start:end]


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    patched = policy.prepare(Path(sys.argv[1]).read_text())
    code = STUBS + extract(patched).replace("#if !defined(USE_RT3352_MII)", "#if 1") + TESTS
    with tempfile.TemporaryDirectory() as work:
        c_file, binary = Path(work, "policy.c"), Path(work, "policy")
        c_file.write_text(code)
        subprocess.run(["gcc", "-std=gnu99", "-Wall", "-Wextra", "-Werror", "-Wno-unused-function",
                        str(c_file), "-o", str(binary)], check=True)
        subprocess.run([str(binary)], check=True)


if __name__ == "__main__":
    main()
