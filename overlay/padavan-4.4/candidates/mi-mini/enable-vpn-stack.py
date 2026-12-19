#!/usr/bin/env python3
"""Enable the WR1200JS VPN stack on Mi Mini, or verify it in the built image.

    enable-vpn-stack.py <kernel-source>                 prepare the SDK
    enable-vpn-stack.py <kernel-source> --verify-image  check romfs and configs

Run the shared VPN scripts (AmneziaWG, wg2 server, profiles, QR export,
handshake status) on the Mi Mini SDK first. They gate board-specific code on
BOARD_WR1200JS; Mi Mini builds define BOARD_MIMINI, so this rewrites those
conditions and the wg2 install rule for the MI-MINI product. Mi Mini has no
connected-devices radio hooks, so the 5 s httpd loop that drives the VPN
handshake sampler gets empty device callbacks.
"""

import argparse
import re
import sys
from pathlib import Path

WG2_RULE = 'ifeq ($(subst ",,$(CONFIG_FIRMWARE_PRODUCT_ID)),WR1200JS)'
DEVICE_STUBS = """
#if defined(BOARD_MIMINI)
/* Mi Mini: no connected-devices radio sampler; the VPN sampler shares the loop. */
void wr_device_background_tick(void) {}
void wr_device_background_close(void) {}
#endif
"""
SOURCE_SUFFIXES = {".c", ".h", ".inc"}


def fail(message):
    raise SystemExit("Mi Mini VPN stack: " + message)


def prepare(root):
    user = root / "trunk/user"
    if not (user / "amneziawg/Makefile").is_file() or not (user / "wr-vpn-profiles").is_dir():
        fail("run the shared AmneziaWG and VPN profile scripts first")
    changed = 0
    for path in sorted(user.rglob("*")):
        if path.suffix not in SOURCE_SUFFIXES or not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="surrogateescape")
        if "defined(BOARD_WR1200JS)" in text:
            path.write_text(text.replace("defined(BOARD_WR1200JS)", "defined(BOARD_MIMINI)"),
                            encoding="utf-8", errors="surrogateescape")
            changed += 1
    makefile = user / "amneziawg/Makefile"
    text = makefile.read_text(encoding="utf-8")
    if text.count(WG2_RULE) != 1:
        fail("unexpected wg2 install rule")
    makefile.write_text(text.replace(WG2_RULE, WG2_RULE.replace("WR1200JS", "MI-MINI")),
                        encoding="utf-8")
    web = user / "httpd/web_ex.c"
    text = web.read_text(encoding="utf-8")
    if "wr_device_background_tick" in text or "extern void wr_device_background_tick" not in \
            (user / "httpd/httpd.c").read_text(encoding="utf-8"):
        fail("unexpected httpd background loop state")
    web.write_text(text.rstrip("\n") + "\n" + DEVICE_STUBS, encoding="utf-8")
    left = [str(p.relative_to(root)) for p in user.rglob("*")
            if p.is_file() and p.suffix in SOURCE_SUFFIXES | {""} and
            "BOARD_WR1200JS" in p.read_text(encoding="utf-8", errors="ignore")]
    if left:
        fail("BOARD_WR1200JS remains in " + ", ".join(left))
    print(f"Mi Mini VPN stack enabled: {changed} sources now use BOARD_MIMINI; wg2 installs for MI-MINI")


def verify_image(root):
    trunk = root / "trunk"
    romfs = trunk / "romfs"
    www = romfs / "www"
    errors = []

    def need(condition, message):
        if not condition:
            errors.append(message)

    def text(path):
        return path.read_text(encoding="utf-8", errors="ignore") if path.is_file() else ""

    def binary(path):
        return path.read_bytes() if path.is_file() else b""

    kernel = text(trunk / "linux-4.4.x/.config").splitlines()
    firmware = text(trunk / ".config").splitlines()
    for line in ("CONFIG_WIREGUARD=y", "CONFIG_AMNEZIAWG=m"):
        need(line in kernel, "kernel config lacks " + line)
    for line in ("CONFIG_FIRMWARE_INCLUDE_WIREGUARD=y", "CONFIG_FIRMWARE_INCLUDE_AMNEZIAWG=y"):
        need(line in firmware, "firmware config lacks " + line)
    modules = list((romfs / "lib/modules").rglob("amneziawg.ko"))
    need(len(modules) == 1, "amneziawg.ko missing from ROMFS")
    for name in ("usr/bin/awg", "usr/bin/wg-standard", "usr/bin/wgc.sh", "usr/bin/wgs.sh",
                 "usr/bin/wg2-server.sh", "usr/sbin/wr-vpn-profiles-service"):
        path = romfs / name
        need(path.is_file() and path.stat().st_mode & 0o111, name + " missing or not executable")
    for name in ("usr/bin/awg", "usr/bin/wg-standard"):
        need(binary(romfs / name)[:4] == b"\x7fELF", name + " is not an ELF binary")
    need(binary(romfs / "usr/bin/awg") != binary(romfs / "usr/bin/wg-standard"),
         "wg-standard and awg are the same binary")
    need((romfs / "sbin/update_resolvconf").is_symlink(), "update_resolvconf link missing")
    need(text(www / "amneziawg.json") != "", "amneziawg.json missing")
    for script in ("wgc.sh", "wgs.sh"):
        need("/lib/modules/3.4.113/" not in text(romfs / "usr/bin" / script),
             script + " refers to the 3.4 kernel modules")
    need(text(romfs / "usr/bin/wgs.sh").count("wg_awg_options()") >= 1, "wgs.sh lacks AmneziaWG options")
    vpncli, vpnsrv = text(www / "vpncli.asp"), text(www / "vpnsrv.asp")
    for marker in ("found_app_awg", 'name="vpnc_wg_protocol"', "<% wr_vpn_profile_rows(); %>",
                   "wr_vpn_action.cgi", "wr_vpn_create.cgi", "wr_vpn_edit.cgi",
                   'id="wr_vpn_editor"', 'id="wr_vpn_refresh"', 'id="wr_vpn_handshake_status"'):
        need(marker in vpncli, "vpncli.asp lacks " + marker)
    for marker in ("found_app_awg", 'name="vpns_wg_protocol"', 'name="vpns_awg_jc"',
                   'id="wg2_server_panel"', "/wifi-qrcode-renderer.js", "wrVPNQrPayload",
                   "new WRWifiQRCode(qr,", 'id="wr_vpn_handshake_status"'):
        need(marker in vpnsrv, "vpnsrv.asp lacks " + marker)
    need("/qrcode.min.js" not in vpnsrv, "vpnsrv.asp still loads qrcode.min.js")
    need((www / "wifi-qrcode-renderer.js").is_file(), "wifi-qrcode-renderer.js missing")
    httpd = binary(romfs / "usr/sbin/httpd")
    for marker in ("vpnc_wg_protocol", "vpns_wg_protocol", "wr_vpn_profile_rows", "wr_vpn_action.cgi",
                   "wr_vpn_create.cgi", "wr_vpn_edit.cgi", "wr_vpn_profile_observation",
                   "ApplyWG2Server", "WG2ServerStatus", "WG2PeerExportInfo", "wr_vpn_status",
                   "wr_vpn_handshake_state", "found_app_wg2_server"):
        need(marker.encode() in httpd, "httpd lacks " + marker)
    for field in ("jc", "jmin", "jmax", "s1", "s2", "h1", "h2", "h3", "h4"):
        need(("vpns_awg_" + field).encode() in httpd, "httpd lacks vpns_awg_" + field)
    rc = binary(romfs / "sbin/rc")
    for marker in ("apply_wg2_server", "start_wg2_server", "WR_WG2_FORWARD", "WR_WG2_SNAT",
                   "/usr/bin/wg2-server.sh"):
        need(marker.encode() in rc, "rc lacks " + marker)
    for dictionary in ("EN.dict", "UK.dict", "RU.dict"):
        content = text(www / dictionary)
        for key in ("WRVPN_EDIT_HELP=", "WRVPN_STORAGE_HELP=", "WRHSUnknown="):
            need(re.search("^" + re.escape(key) + ".", content, re.M) is not None,
                 dictionary + " lacks " + key.rstrip("="))
    for legacy in ("usr/sbin/pptpd", "usr/sbin/xl2tpd", "usr/lib/pppd/pptp.so", "usr/lib/pppd/pppol2tp.so"):
        need(not (romfs / legacy).exists(), legacy + " should be excluded like on WR1200JS")
    if errors:
        for message in errors:
            print("FAIL " + message, file=sys.stderr)
        raise SystemExit(1)
    print("PASS Mi Mini VPN image: WireGuard, AmneziaWG, wg2 server, profiles, QR export, handshake status")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", type=Path)
    parser.add_argument("--verify-image", action="store_true")
    args = parser.parse_args()
    (verify_image if args.verify_image else prepare)(args.source)


if __name__ == "__main__":
    main()
