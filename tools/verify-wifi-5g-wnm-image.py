#!/usr/bin/env python3
"""Verify Padavan 5 GHz 802.11v (BTM) code in the built kernel and shipped image.

MT7612E boards use the vendor WNM module (tools/mt7612e-wnm.sh). SNR-ME1 and Archer C20 v4 use MT7610E
with the original BTM implementation from tools/prepare-mt7610-wnm.py.
"""
import argparse
import importlib.util
import hashlib
import json
import re
import struct
import subprocess
import sys
from pathlib import Path

SYMBOLS = ("WNM_ReadParametersFromFile", "WNM_Action", "WNMCtrlInit", "PeerWNMAction")
# The MT7615 driver handles WNM action frames in PeerWNMAction and has no WNM_Action.
MT7615_SYMBOLS = ("WNM_ReadParametersFromFile", "WNMCtrlInit", "PeerWNMAction")
MT7610_SYMBOLS = ("Mt7610BtmReadProfile", "Mt7610PeerWnmAction", "Mt7610BtmExtCap", "Mt7610BtmUpdateStation",
                  "Set_Mt7610BtmReq_Proc", "Set_Mt7610BtmNeighbor_Proc", "Show_Mt7610Btm_Proc",
                  "mt7610_btm_build_request", "mt7610_btm_parse")
sys.path.insert(0, str(Path(__file__).resolve().parent / "recipient"))
from registry import BOARD_MACROS

# Capability records of the boards with MT7610E.
MT7610_MODELS = {"SNR-ME1": "snr-me1.json", "TL_C20-V4": "archer-c20-v4.json"}
MT7615_MODELS = ("K2P",)
DRIVER = "linux-4.4.x/drivers/net/wireless/mediatek"
KV_LABEL = "<#WLANConfig11n_80211kv#>"
V_LABEL = "<th>802.11v</th>"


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


def mt7610_source_checks(wireless):
    spec = importlib.util.spec_from_file_location("prepare_mt7610_wnm", Path(__file__).with_name("prepare-mt7610-wnm.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.verify_driver(wireless)


def mt7610_capability_manifest_checks(model):
    manifest_path = Path(__file__).with_name("wifi-capabilities") / "boards" / MT7610_MODELS[model]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    feature = manifest.get("features", {}).get("roaming_5ghz", {})
    return {
        "capability_manifest_board": manifest.get("board") == model,
        "capability_manifest_status": feature.get("status") == "build-verified-runtime-unverified",
        "capability_manifest_radio": feature.get("radio") == "MT7610E",
        "capability_manifest_module": feature.get("module") == "mt7610_ap.ko",
        "capability_manifest_standard": feature.get("standard") == "IEEE 802.11v BSS Transition Management",
        "capability_manifest_driver_flag": feature.get("driver_flag") == "MT7610_WNM_BTM_SUPPORT",
        "capability_manifest_extended_capability": feature.get("extended_capabilities_bit") == 19,
        "capability_manifest_profile_key": feature.get("profile_key") == "WNMEnable",
        "capability_manifest_factory_off": feature.get("factory_default") == "0",
        "capability_manifest_build_verified": feature.get("build_verified") is True,
        "capability_manifest_runtime_unverified": feature.get("runtime_verified") is False,
        "capability_manifest_evidence": "docs/evidence/SNR-MT7610E-WNM-BTM-2026-12-23.md" in feature.get("evidence", []),
    }


def audit(tree, nm, model="WR1200JS"):
    trunk = tree / "trunk"
    mt7610 = model in MT7610_MODELS
    mt7615 = model in MT7615_MODELS
    radio = "mt7610_ap" if mt7610 else "mt_7615e" if mt7615 else "mt76x2_ap"
    source_folder = "mt7615_ap" if mt7615 else radio
    symbols = MT7610_SYMBOLS if mt7610 else MT7615_SYMBOLS if mt7615 else SYMBOLS
    module = trunk / DRIVER / source_folder / (radio + ".ko")
    checks = {}
    chip = "MT7610E" if mt7610 else "MT7615D" if mt7615 else "MT7612E"
    result = {"model": model, "scope": f"5 GHz {chip} 802.11v (BTM) compiled driver and ROMFS presence; "
              "BTM frames and client behavior unverified", "runtime_verified": False, "checks": checks,
              "required_symbols": list(symbols), "errors": []}
    try:
        if model != "WR1200JS":
            config = (trunk / ".config").read_text().splitlines()
            config_product = next((line for line in config if line.startswith("CONFIG_FIRMWARE_PRODUCT_ID=")), None)
            expected_product = f'CONFIG_FIRMWARE_PRODUCT_ID="{model}"'
            checks["board_product_selected"] = config_product == expected_product
        if mt7610:
            checks.update(mt7610_source_checks(trunk / DRIVER))
            checks.update(mt7610_capability_manifest_checks(model))
        elif mt7615:
            # The vendor driver has 802.11v and its own kernel option.
            kernel = (trunk / "linux-4.4.x/.config").read_text().splitlines()
            checks["wnm_option_selected"] = kernel.count("CONFIG_WNM_SUPPORT=y") == 1
            wnm = (trunk / DRIVER / "mt7615/embedded/common/wnm.c").read_text()
            checks["profile_reads_wnmenable"] = wnm.count('RTMPGetKeyParameter("WNMEnable"') == 1
        else:
            makefile = (trunk / DRIVER / "mt76x2_ap/Makefile").read_text()
            checks["wnm_object_selected"] = makefile.count("$(RT_DRV_PATH)/common/wnm.o") == 1
            checks["wnm_flags_selected"] = makefile.count("-DDOT11V_WNM_SUPPORT -DCONFIG_DOT11V_WNM") == 1
            wnm = (trunk / DRIVER / "mt76x2/common/wnm.c").read_text()
            checks["profile_reads_wnmenable"] = wnm.count('RTMPGetKeyParameter("WNMEnable"') == 1
        require_mips_module(module)
        checks["linked_module_mips_elf"] = True
        result["missing_symbols"] = sorted(set(symbols) - code_symbols(nm, module))
        checks["wnm_code_linked"] = not result["missing_symbols"]
        result["linked_module_sha256"] = digest(module)
        shipped = list((trunk / "romfs/lib/modules").rglob(radio + ".ko"))
        checks["one_shipped_radio_module"] = len(shipped) == 1
        if len(shipped) == 1:
            require_mips_module(shipped[0])
            checks["shipped_module_mips_elf"] = True
            result["romfs_module_sha256"] = digest(shipped[0])
            result["missing_shipped_symbols"] = sorted(set(symbols) - code_symbols(nm, shipped[0]))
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
        if mt7610:
            # MT7610E has no 802.11k (RRM) code, so the selector must claim 802.11v only.
            checks[key + "_control"] = 'name="' + key + '"' in page and page.count(V_LABEL) == 1 and KV_LABEL not in page
        else:
            checks[key + "_control"] = 'name="' + key + '"' in page and page.count(KV_LABEL) == 1
        checks[key + "_backend"] = bool(re.search(r'\{\s*"' + key + r'"\s*,\s*""\s*,\s*NULL\s*,\s*EVM_RESTART_WIFI5\s*\}', variables)) and key.encode() in httpd
        checks[key + "_factory_off"] = re.findall(r'\{\s*"' + key + r'",\s*"([^"\n]*)"\s*\}', defaults) == ["0"]
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        result["errors"].append(str(error))
    result["success"] = bool(checks) and all(checks.values()) and not result["errors"]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--model", choices=tuple(BOARD_MACROS), default="WR1200JS")
    parser.add_argument("--nm", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.source, args.nm, args.model)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(("PASS" if result["success"] else "FAIL") + f" {args.model} 5 GHz 802.11v image gate; runtime remains unverified")
    if not result["success"]:
        failed = [name for name, passed in result["checks"].items() if not passed]
        print("Failed:", ", ".join(failed), result.get("missing_symbols", []), result["errors"], file=sys.stderr)
    return 0 if result["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
