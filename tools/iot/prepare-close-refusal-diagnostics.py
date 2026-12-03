#!/usr/bin/env python3
"""Record close refusals on the isolated WR1200JS driver candidate."""
import hashlib
import json
from pathlib import Path
import sys

source = Path(sys.argv[1])
manifest_path = source.with_suffix(".manifest.json")
manifest = json.loads(manifest_path.read_text())
if manifest.get("production_installed") is not False:
    raise SystemExit("Expected experimental driver manifest")

changes = {}
for name, edits in {
    "include/wr-iot-peer-close-executor.inc": (
        (" if(!accepted)return NDIS_STATUS_FAILURE;\n result=wr_iot_checked_close_body",
         ' if(!accepted){\n  printk_ratelimited(KERN_WARNING "MT7603 checked CLOSE: owner admission refused\\n");\n  return NDIS_STATUS_FAILURE;\n }\n result=wr_iot_checked_close_body'),
    ),
    "hw_ctrl/cmm_asic_mt.c": (
        ("  if (!AsicSetMacTxRx(pAd, ASIC_MAC_RX, FALSE)) return FALSE;",
         '  if (!AsicSetMacTxRx(pAd, ASIC_MAC_RX, FALSE)) {\n   printk_ratelimited(KERN_WARNING "MT7603 checked CLOSE: MAC RX disable failed\\n");\n   return FALSE;\n  }'),
        ("  if (arb == 0xffffffffU || !(arb & MT_ARB_SCR_RXDIS)) return FALSE;",
         '  if (arb == 0xffffffffU || !(arb & MT_ARB_SCR_RXDIS)) {\n   printk_ratelimited(KERN_WARNING "MT7603 checked CLOSE: ARB_SCR RX readback %08x\\n", arb);\n   return FALSE;\n  }'),
        ("  if (rqcr == 0xffffffffU || (rqcr & ARB_RQCR_RX_START)) return FALSE;",
         '  if (rqcr == 0xffffffffU || (rqcr & ARB_RQCR_RX_START)) {\n   printk_ratelimited(KERN_WARNING "MT7603 checked CLOSE: ARB_RQCR RX readback %08x\\n", rqcr);\n   return FALSE;\n  }'),
    ),
}.items():
    path = source / name
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != manifest["candidate_driver_sha256"][name]:
        raise SystemExit(f"Candidate source drift: {name}")
    text = data.decode()
    if name.endswith("cmm_asic_mt.c"):
        start = text.index("BOOLEAN wr_iot_mt_prepare_close_rx(")
        end = text.index("BOOLEAN wr_iot_mt_radio_off_checked(", start)
    else:
        start, end = 0, len(text)
    body = text[start:end]
    for old, new in edits:
        if body.count(old) != 1:
            raise SystemExit(f"Changed diagnostic anchor: {name}: {old}")
        body = body.replace(old, new)
    changes[name] = (text[:start] + body + text[end:]).encode()

for name, data in changes.items():
    (source / name).write_bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    manifest["candidate_driver_sha256"][name] = digest
    if name in manifest.get("merged_driver_sha256", {}):
        manifest["merged_driver_sha256"][name] = digest
manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
