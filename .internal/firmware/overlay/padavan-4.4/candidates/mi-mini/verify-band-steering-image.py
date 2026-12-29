#!/usr/bin/env python3
"""Verify that the Mi Mini image carries Band Steering on both radios.

    verify-band-steering-image.py <Mi Mini SDK root> --nm <target nm> --output <json>

Another board with this code names its kernel and module drivers.

Project rule: Band Steering ships only where every radio supports it. On Mi
Mini both radios run the MT7612E steering code: the MT7612E driver as
pinned, and the MT7620A driver (rt2860v2) with that code transplanted from
the prepared mt76x2 tree (transplant-band-steering.py). Both carry the
WR1200JS driver extensions, the WR1200JS service (tools/band-steering) runs
the pair in the MT76X2 protocol, and Classic shows its single control.

This checks the built tree and the ROMFS: kernel selector, both driver
objects and their shared message layout, the steering entry points in
vmlinux and in mt76x2_ap.ko, the daemon and its 2.4 GHz protocol (run under
QEMU), RC lifecycle, factory OFF default and the Classic control.
The shared ELF closure and status page are checked by
tools/band-steering/verify-package-closure.py and verify-status-image.py.
It is image evidence, not a device test.
"""

import argparse
import json
import subprocess
from pathlib import Path

MEDIATEK = "linux-4.4.x/drivers/net/wireless/mediatek"
EXTENSIONS = ("case 0x72: { /* WR_GRANT_QUERY",
              "if (!(table->bEnabled ^ enable) && enable)",
              "request.Action != BNDSTRG_ONOFF",
              "if (!pEntry || pEntry->apidx != MAIN_MBSSID)")
ENTRY_POINTS = ("BndStrg_MsgHandle", "BndStrg_CheckConnectionReq", "BndStrg_Init")
RC_TEXT = (b"/usr/sbin/wr-band-steering",
           b"Owned daemon exited: clean=",
           b"Wi-Fi apply left steering disabled: requested=",
           b"Apply failed: state=",
           b"Boot profile write failed; wireless modules not loaded",
           b"Shutdown OFF acknowledgement unverified")


def defined_text_symbols(nm, path):
    output = subprocess.run([nm, "--defined-only", str(path)], check=True,
                            capture_output=True, text=True).stdout
    return {fields[2] for fields in (line.split() for line in output.splitlines())
            if len(fields) == 3 and fields[1] in "Tt"}


def mips_elf(path):
    head = path.read_bytes()[:20]
    return head[:6] == b"\x7fELF\x01\x01" and head[18:20] == b"\x08\x00"


def verify(trunk, nm, builtin, module_driver, module_file):
    romfs = trunk / "romfs"
    checks = {}

    def check(name, ok):
        checks[name] = bool(ok)

    firmware = (trunk / ".config").read_text(encoding="utf-8").splitlines()
    kernel = (trunk / "linux-4.4.x/.config").read_text(encoding="utf-8").splitlines()
    check("firmware_selector", "CONFIG_FIRMWARE_INCLUDE_WR_BAND_STEERING=y" in firmware)
    check("kernel_selector", "CONFIG_RT_BAND_STEERING=y" in kernel)
    drivers = {name: trunk / MEDIATEK / name for name in dict.fromkeys((builtin, module_driver, "mt76x2"))}
    for name, driver in drivers.items():
        if name in (builtin, module_driver):
            check(f"{name}_object", (driver / "ap/ap_band_steering.o").is_file())
        source = (driver / "ap/ap_band_steering.c").read_text(encoding="utf-8")
        for token in EXTENSIONS[:3]:
            check(f"{name}_extension_{token[:24]}", source.count(token) == 1)
    for name in [name for name in drivers if name != "mt76x2"]:
        check(f"{name}_main_bss_by_apidx", EXTENSIONS[3] in
              (drivers[name] / "ap/ap_band_steering.c").read_text(encoding="utf-8"))
        check(f"{name}_transplant_marker", (drivers[name] / "include/band_steering.mi-mini-transplant").is_file())
        check(f"{name}_shared_message_layout",
              (drivers[name] / "include/band_steering_def.h").read_bytes()
              == (drivers["mt76x2"] / "include/band_steering_def.h").read_bytes())
    vmlinux = defined_text_symbols(nm, trunk / "linux-4.4.x/vmlinux")
    modules = sorted(romfs.glob("lib/modules/*/kernel/drivers/net/wireless/mediatek/**/" + module_file))
    check(f"{module_file}_present", len(modules) == 1)
    module = defined_text_symbols(nm, modules[0]) if modules else set()
    for symbol in ENTRY_POINTS:
        check(f"vmlinux_{symbol}", symbol in vmlinux)
        check(f"{module_file}_{symbol}", symbol in module)
    for name in ("wr-band-steering", "wr-band-steering-ctl"):
        path = romfs / "usr/sbin" / name
        check(f"{name}_mips_elf", path.is_file() and mips_elf(path))
    daemon = subprocess.run(["qemu-mipsel-static", "-L", str(romfs), str(romfs / "usr/sbin/wr-band-steering"),
                             "--help"], capture_output=True, text=True, timeout=30)
    check("daemon_2g_protocol_mt76x2", daemon.returncode == 0 and
          "2.4 GHz driver protocol: WR_MT76X2" in daemon.stdout.splitlines())
    rc = (romfs / "sbin/rc").read_bytes()
    for text in RC_TEXT:
        check(f"rc_{text.decode()[:32]}", text in rc)
    check("factory_off_default", b"wr_bs_enable" in (romfs / "lib/libshared.so").read_bytes())
    page = (romfs / "www/Advanced_WAdvanced2g_Content.asp").read_text(encoding="utf-8")
    check("classic_control", 'name="wr_bs_enable"' in page and "<#WR_BS_Title#>" in page)
    for language in ("EN", "UK", "RU"):
        dictionary = romfs / "www" / f"{language}.dict"
        check(f"{language}_dictionary", dictionary.is_file() and b"WR_BS_Title=" in dictionary.read_bytes())
    web_ex = (trunk / "user/httpd/web_ex.c").read_text(encoding="utf-8")
    check("stock_5g_control_hidden", "\thas_2g_band_steering = 1;\n\thas_5g_band_steering = 0;\n" in web_ex)
    return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sdk", type=Path, help="Padavan SDK root (contains trunk/)")
    parser.add_argument("--board", default="Mi Mini")
    parser.add_argument("--builtin", default="mi-mini", help="directory of the driver inside the kernel")
    parser.add_argument("--module", default="mt76x2", help="directory of the driver built as a module")
    parser.add_argument("--module-file", default="mt76x2_ap.ko")
    parser.add_argument("--nm", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    checks = verify(args.sdk / "trunk", args.nm, args.builtin, args.module, args.module_file)
    failed = sorted(name for name, ok in checks.items() if not ok)
    args.output.write_text(json.dumps({"image_verified": not failed, "runtime_verified": False,
                                       "checks": checks}, indent=2) + "\n", encoding="utf-8")
    if failed:
        raise SystemExit(f"{args.board} image Band Steering checks failed: " + ", ".join(failed))
    print(f"PASS {args.board} image Band Steering on both radios ({len(checks)} checks)")


if __name__ == "__main__":
    main()
