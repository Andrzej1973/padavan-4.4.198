#!/usr/bin/env python3
"""Give the Mi Mini 2.4 GHz driver the MT7612E Band Steering implementation.

    transplant-band-steering.py <rt2860v2 candidate> <pinned mt76x2 driver dir>

rt2860v2 (MT7620A) carries an older Band Steering generation: a 24-byte
BNDSTRG_MSG without ReturnCode/TableIndex and an older ACTION_CODE
numbering. The pinned mt76x2 driver (MT7612E, the Mi Mini 5 GHz radio and
the WR1200JS 5 GHz radio) carries the newer one, which the WR1200JS
steering daemon and its driver extensions speak (32-byte message,
MT76X2 protocol). Both drivers come from the same MediaTek code base and
call Band Steering through the same entry points, so this copies the
mt76x2 ap_band_steering.c, band_steering.h and band_steering_def.h into
rt2860v2 and moves the rt2860v2 iwpriv table to the mt76x2 settings.
Both Mi Mini radios then speak one protocol.

The rt2860v2 probe-request call ignored the steering decision; the
mt76x2 generation returns it and withholds the probe response, as the
daemon expects, so ap_sync.c moves to that use. BndStrg_IsClientStay
only acts on 5 GHz, so the 2.4 GHz MAC table maintenance needs no hook.
"""

import argparse
import hashlib
import shutil
from pathlib import Path

FILES = ("ap/ap_band_steering.c", "include/band_steering.h", "include/band_steering_def.h")
OLD_SETTINGS = '\t{"BndStrgRssiCheck", \tSet_BndStrg_RssiCheck},\n'
NEW_SETTINGS = ('\t{"BndStrgRssiDiff", \tSet_BndStrg_RssiDiff},\n'
                '\t{"BndStrgRssiLow", \t\tSet_BndStrg_RssiLow},\n')
OLD_CHECK_TIME = '\t{"BndStrgCheckTime", \tSet_BndStrg_CheckTime5G},\n'
PROBE_LOCALS = "\tBOOLEAN\t\tbRequestRssi=FALSE;\n"
OLD_PROBE = """										Elem->Rssi2,
										NULL);
#endif /* BAND_STEERING */
"""
NEW_PROBE = """										Elem->Rssi2,
										&bBndStrgCheck);
		/* Withhold the probe response while steering keeps the client off this band. */
		if (bBndStrgCheck == FALSE)
			return;
#endif /* BAND_STEERING */
"""
NEW_CHECK_TIME = (OLD_CHECK_TIME + '\t{"BndStrgCndChk", \tSet_BndStrg_CndChkFlag},\n'
                  '\t{"BndStrgFrmChk", \tSet_BndStrg_FrmChkFlag},\n')


def transplant(candidate, donor):
    marker = candidate / "include/band_steering.mi-mini-transplant"
    if marker.exists():
        raise SystemExit("Band Steering already transplanted")
    record = []
    for name in FILES:
        source = donor / name
        if not source.is_file() or not (candidate / name).is_file():
            raise SystemExit("Missing Band Steering source: " + name)
        shutil.copyfile(source, candidate / name)
        record.append(f"{hashlib.sha256(source.read_bytes()).hexdigest()}  {name}")
    cfg = candidate / "ap/ap_cfg.c"
    text = cfg.read_text()
    for old, new in ((OLD_SETTINGS, NEW_SETTINGS), (OLD_CHECK_TIME, NEW_CHECK_TIME)):
        if text.count(old) != 1:
            raise SystemExit("Unexpected rt2860v2 Band Steering settings table")
        text = text.replace(old, new)
    cfg.write_text(text)
    sync = candidate / "ap/ap_sync.c"
    text = sync.read_text()
    if text.count(OLD_PROBE) != 1 or text.count(PROBE_LOCALS) != 1:
        raise SystemExit("Unexpected rt2860v2 probe-request Band Steering call")
    text = text.replace(PROBE_LOCALS, PROBE_LOCALS + "#ifdef BAND_STEERING\n\tBOOLEAN\t\tbBndStrgCheck = TRUE;\n#endif\n")
    sync.write_text(text.replace(OLD_PROBE, NEW_PROBE))
    marker.write_text("mt76x2 Band Steering sources (sha256):\n" + "\n".join(record) + "\n")
    print("Band Steering transplanted from mt76x2 into rt2860v2")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("donor", type=Path)
    args = parser.parse_args()
    transplant(args.candidate, args.donor)
