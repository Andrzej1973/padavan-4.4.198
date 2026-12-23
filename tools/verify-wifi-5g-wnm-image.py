#!/usr/bin/env python3
"""Verify Padavan 5 GHz (MT7612E) 802.11v code in the built kernel and shipped image."""
import argparse
import hashlib
import json
import re
import struct
import subprocess
from pathlib import Path

SYMBOLS = ("WNM_ReadParametersFromFile", "WNM_Action", "WNMCtrlInit", "PeerWNMAction")
DRIVER = "linux-4.4.x/drivers/net/wireless/mediatek"


def require_mips_module(path):
    data = path.read_bytes()
    if len(data) < 52 or data[:7] != b"\x7fELF\x01\x01\x01" or struct.unpack_from("<HH", data, 16) != (1, 8):
        raise ValueError("Expected little-endian ELF32 MIPS relocatable module: " + str(path))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def code_symbols(nm, module):
    output = subprocess.check_output([nm, "--defined-only", str(module)], text=True, timeout=30)
    # Require executable code symbols, not undefined, data or incidental strings.
    return {parts[-1] for line in output.splitlines() if len(parts := line.split()) >= 3 and parts[-2] in ("T", "t")}


def audit(tree, nm, model="WR1200JS"):
    trunk = tree / "trunk"
    module = trunk / DRIVER / "mt76x2_ap/mt76x2_ap.ko"
    checks = {}
    result = {"model": model, "scope": "5 GHz MT7612E 802.11v (BTM) compiled driver and ROMFS presence; "
              "BTM frames and client behavior unverified", "runtime_verified": False, "checks": checks,
              "required_symbols": list(SYMBOLS), "errors": []}
    try:
        if model != "WR1200JS":
            config = (trunk / ".config").read_text().splitlines()
            config_product = next((line for line in config if line.startswith("CONFIG_FIRMWARE_PRODUCT_ID=")), None)
            expected_product = f'CONFIG_FIRMWARE_PRODUCT_ID="{model}"'
            checks["board_product_selected"] = config_product == expected_product
        makefile = (trunk / DRIVER / "mt76x2_ap/Makefile").read_text()
        checks["wnm_object_selected"] = makefile.count("$(RT_DRV_PATH)/common/wnm.o") == 1
        checks["wnm_flags_selected"] = makefile.count("-DDOT11V_WNM_SUPPORT -DCONFIG_DOT11V_WNM") == 1
        wnm = (trunk / DRIVER / "mt76x2/common/wnm.c").read_text()
        checks["profile_reads_wnmenable"] = wnm.count('RTMPGetKeyParameter("WNMEnable"') == 1
        require_mips_module(module)
        checks["linked_module_mips_elf"] = True
        result["missing_symbols"] = sorted(set(SYMBOLS) - code_symbols(nm, module))
        checks["wnm_code_linked"] = not result["missing_symbols"]
        result["linked_module_sha256"] = digest(module)
        shipped = list((trunk / "romfs/lib/modules").rglob("mt76x2_ap.ko"))
        checks["one_shipped_radio_module"] = len(shipped) == 1
        if len(shipped) == 1:
            require_mips_module(shipped[0])
            checks["shipped_module_mips_elf"] = True
            result["romfs_module_sha256"] = digest(shipped[0])
            result["missing_shipped_symbols"] = sorted(set(SYMBOLS) - code_symbols(nm, shipped[0]))
            checks["shipped_wnm_code_linked"] = not result["missing_shipped_symbols"]
        source = (trunk / "user/rc/ralink.c").read_text()
        # One shared generator writes WNMEnable for both radios (is_aband selects wl_/rt_).
        checks["single_wnm_record"] = source.count('"WNMEnable=') == 1
        checks["single_kvr_emitter"] = source.count("WR_KVR_SINGLE_RECORD") == 1
        page = (trunk / "romfs/www/Advanced_WAdvanced_Content.asp").read_text()
        variables = (trunk / "user/httpd/variables.c").read_text()
        defaults = (trunk / "user/shared/defaults.c").read_text()
        httpd = (trunk / "romfs/usr/sbin/httpd").read_bytes()
        key = "wl_HT_80211KV"
        checks[key + "_control"] = 'name="' + key + '"' in page and page.count("<#WLANConfig11n_80211kv#>") == 1
        checks[key + "_backend"] = bool(re.search(r'\{\s*"' + key + r'"\s*,\s*""\s*,\s*NULL\s*,\s*EVM_RESTART_WIFI5\s*\}', variables)) and key.encode() in httpd
        checks[key + "_factory_off"] = re.findall(r'\{\s*"' + key + r'",\s*"([^"\n]*)"\s*\}', defaults) == ["0"]
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        result["errors"].append(str(error))
    result["success"] = bool(checks) and all(checks.values()) and not result["errors"]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--model", choices=("WR1200JS", "MI-MINI", "MI-4", "RT-AC1200GU", "MI-R3Gv2"), default="WR1200JS")
    parser.add_argument("--nm", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.source, args.nm, args.model)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(("PASS" if result["success"] else "FAIL") + f" {args.model} 5 GHz 802.11v image gate; runtime remains unverified")
    return 0 if result["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
