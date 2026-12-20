#!/usr/bin/env python3
"""Give the Mi Mini 2.4 GHz driver the prepared MT7612E Band Steering code.

    transplant-band-steering.py <rt2860v2 candidate> <prepared mt76x2 driver dir>

rt2860v2 (MT7620A) carries an older Band Steering generation: a 24-byte
BNDSTRG_MSG without ReturnCode/TableIndex and an older ACTION_CODE
numbering. The pinned mt76x2 driver (MT7612E, the Mi Mini 5 GHz radio and
the WR1200JS 5 GHz radio) carries the newer one, which the WR1200JS
steering daemon speaks (32-byte message, MT76X2 protocol). Both drivers
come from the same MediaTek code base and call Band Steering through the
same entry points, so this copies the mt76x2 ap_band_steering.c,
band_steering.h and band_steering_def.h into rt2860v2 and moves the
rt2860v2 iwpriv table to the mt76x2 settings. Both Mi Mini radios then
speak one protocol, and band_steering_def.h (the message layout) is the
same file in both drivers.

The donor must already carry the WR1200JS driver extensions
(tools/band-steering: grant query, OFF acknowledgement, uninitialized OFF
and main-BSS-only admission), so the 2.4 GHz radio gets exactly the code
the 5 GHz radio runs. The script refuses an unprepared donor.

Names of the newer driver base are mapped to their rt2860v2 equals:
- the PHY mode is the RT_802_11_PHY_MODE enum, tested by
  PHY_MODE_IS_5G_BAND (false on the 2.4 GHz MT7620A, as WMODE_CAP_5G is);
- MULTISSID_STRUCT has no wifi_dev: the BSSID is MBSSID[n].Bssid, a MAC
  entry names its BSS by apidx, and the admission macro takes the BSS
  structure, compared with MBSSID[MAIN_MBSSID]. ap_auth.c passes its BSS;
  ap_sync.c passes NULL, as mt76x2 does, so probe requests are not
  steered on either radio (authentication is).
Every other symbol, member, prototype and iwpriv handler the copied files
use exists in rt2860v2 with the same signature. BndStrg_IsClientStay only
acts on 5 GHz, so the 2.4 GHz MAC table maintenance needs no hook.
"""

import argparse
import hashlib
import shutil
from pathlib import Path

FILES = ("ap/ap_band_steering.c", "include/band_steering.h", "include/band_steering_def.h")
# The donor is the mt76x2 tree after the WR1200JS driver preparers.
PREPARED = {
    "ap/ap_band_steering.c": ("case 0x72: { /* WR_GRANT_QUERY",
                              "if (copy_from_user(&msg, wrq->u.data.pointer, wrq->u.data.length))",
                              "if (!(table->bEnabled ^ enable) && enable)",
                              "request.Action != BNDSTRG_ONOFF",
                              "pEntry->wdev->func_idx != MAIN_MBSSID"),
    "include/band_steering.h": ("wr_bss_wdev->func_idx != MAIN_MBSSID",),
}
OLD_SETTINGS = '\t{"BndStrgRssiCheck", \tSet_BndStrg_RssiCheck},\n'
NEW_SETTINGS = ('\t{"BndStrgRssiDiff", \tSet_BndStrg_RssiDiff},\n'
                '\t{"BndStrgRssiLow", \t\tSet_BndStrg_RssiLow},\n')
OLD_CHECK_TIME = '\t{"BndStrgCheckTime", \tSet_BndStrg_CheckTime5G},\n'
NEW_CHECK_TIME = (OLD_CHECK_TIME + '\t{"BndStrgCndChk", \tSet_BndStrg_CndChkFlag},\n'
                  '\t{"BndStrgFrmChk", \tSet_BndStrg_FrmChkFlag},\n')
PROBE_LOCALS = "\tBOOLEAN\t\tbRequestRssi=FALSE;\n"
# The newer macro stores its result through the last argument.
OLD_PROBE = """										Elem->Rssi2,
										NULL);
#endif /* BAND_STEERING */
"""
NEW_PROBE = """										Elem->Rssi2,
										&bBndStrgCheck);
		if (bBndStrgCheck == FALSE)
			return;
#endif /* BAND_STEERING */
"""
AUTH_BSS = ("BND_STRG_CHECK_CONNECTION_REQ(\tpAd,\n\t\t\t\t\t\t\t\t\t\tNULL, ",
            "BND_STRG_CHECK_CONNECTION_REQ(\tpAd,\n\t\t\t\t\t\t\t\t\t\t&pAd->ApCfg.MBSSID[apidx], ")
DRIVER_NAMES = {
    "ap/ap_band_steering.c": (
        ("WMODE_CAP_5G(pAd->CommonCfg.PhyMode)", "PHY_MODE_IS_5G_BAND(pAd->CommonCfg.PhyMode)", 2),
        ("pAd->ApCfg.MBSSID[0].wdev.bssid", "pAd->ApCfg.MBSSID[0].Bssid", 2),
        ("\tif (!pEntry || !pEntry->wdev || pEntry->wdev->func_idx != MAIN_MBSSID)\n",
         "\tif (!pEntry || pEntry->apidx != MAIN_MBSSID)\n", 1),
    ),
    "include/band_steering.h": (
        ("struct wifi_dev *wr_bss_wdev = (_wdev);", "MULTISSID_STRUCT *wr_bss_wdev = (_wdev);", 1),
        ("(!wr_bss_wdev || wr_bss_wdev->func_idx != MAIN_MBSSID)",
         "(!wr_bss_wdev || wr_bss_wdev != &(_pAd)->ApCfg.MBSSID[MAIN_MBSSID])", 1),
    ),
}
LEFTOVERS = {"ap/ap_band_steering.c": ("WMODE_", "wdev"),
             "include/band_steering.h": ("wifi_dev", "func_idx")}


def replace_counted(text, old, new, count, what):
    if text.count(old) != count:
        raise SystemExit(f"Unexpected {what}: {old!r}")
    return text.replace(old, new)


def transplant(candidate, donor):
    marker = candidate / "include/band_steering.mi-mini-transplant"
    if marker.exists():
        raise SystemExit("Band Steering already transplanted")
    record = []
    texts = {}
    for name in FILES:
        source = donor / name
        if not source.is_file() or not (candidate / name).is_file():
            raise SystemExit("Missing Band Steering source: " + name)
        text = source.read_text()
        missing = [token for token in PREPARED.get(name, ()) if text.count(token) != 1]
        if missing:
            raise SystemExit(f"{name}: donor lacks the WR1200JS driver extensions: {missing}")
        record.append(f"{hashlib.sha256(source.read_bytes()).hexdigest()}  {name}")
        texts[name] = text
    for name, mappings in DRIVER_NAMES.items():
        for old, new, count in mappings:
            texts[name] = replace_counted(texts[name], old, new, count, "mt76x2 Band Steering source")
        left = [token for token in LEFTOVERS[name] if token in texts[name]]
        if left:
            raise SystemExit(f"{name}: mt76x2-only names left: {left}")
    cfg = candidate / "ap/ap_cfg.c"
    cfg_text = cfg.read_text()
    for old, new in ((OLD_SETTINGS, NEW_SETTINGS), (OLD_CHECK_TIME, NEW_CHECK_TIME)):
        cfg_text = replace_counted(cfg_text, old, new, 1, "rt2860v2 Band Steering settings table")
    sync = candidate / "ap/ap_sync.c"
    sync_text = replace_counted(sync.read_text(), PROBE_LOCALS,
                                PROBE_LOCALS + "#ifdef BAND_STEERING\n\tBOOLEAN\t\tbBndStrgCheck = TRUE;\n#endif\n",
                                1, "rt2860v2 probe-request locals")
    sync_text = replace_counted(sync_text, OLD_PROBE, NEW_PROBE, 1, "rt2860v2 probe-request Band Steering call")
    auth = candidate / "ap/ap_auth.c"
    auth_text = replace_counted(auth.read_text(), *AUTH_BSS, 1, "rt2860v2 authentication Band Steering call")
    for name, text in texts.items():
        (candidate / name).write_text(text)
    cfg.write_text(cfg_text)
    sync.write_text(sync_text)
    auth.write_text(auth_text)
    marker.write_text("Prepared mt76x2 Band Steering sources (sha256):\n" + "\n".join(record) + "\n")
    print("Band Steering transplanted from the prepared mt76x2 driver into rt2860v2")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("donor", type=Path)
    args = parser.parse_args()
    transplant(args.candidate, args.donor)
