#!/usr/bin/env python3
"""Add the original MT7610E 802.11v BSS Transition Management code to the staged driver.

driver WIRELESS  copy tools/mt7610-wnm sources into mt7610/ and insert the hooks
web SDK          label the 5 GHz WNMEnable selector as 802.11v (MT7610E has no 802.11k)
verify WIRELESS  check that every hook is present exactly once (used by the image gate)

The new sources are written from IEEE Std 802.11-2016 and contain no vendor WNM
code. Vendor files only receive calls into them, as the other MT7610E patches do.
"""
import argparse
import re
import shutil
from pathlib import Path

SOURCES = Path(__file__).resolve().parent / "mt7610-wnm"
FILES = {
    "mt7610_btm_frame.h": "include",
    "mt7610_btm.h": "include",
    "mt7610_btm_frame.c": "common",
    "mt7610_btm.c": "common",
}
FLAG = "MT7610_WNM_BTM_SUPPORT"
MAKE_RULES = f"""
# MT7610E 802.11v BSS Transition Management (tools/prepare-mt7610-wnm.py)
$(RT_DRV_NAME)-objs += $(RT_DRV_PATH)/common/mt7610_btm_frame.o
$(RT_DRV_NAME)-objs += $(RT_DRV_PATH)/common/mt7610_btm.o
EXTRA_CFLAGS += -D{FLAG}
"""
PAGE = "trunk/user/www/n56u_ribbon_fixed/Advanced_WAdvanced_Content.asp"
KV_LABEL = "<th><#WLANConfig11n_80211kv#></th>"
V_LABEL = "<th>802.11v</th>"

PROBE_EXT_CAP = re.compile(
    r"\t\t/\* 7\.3\.2\.27 Extended Capabilities IE \*/\n\t\t\{\n\t\t\tULONG TmpLen;\n"
    r"\t\t\tEXT_CAP_INFO_ELEMENT extCapInfo;\n\t\t\tUCHAR extInfoLen;\n"
    r".*?extCapInfo\.BssCoexistMgmtSupport = 1;\n.*?FrameLen \+= TmpLen;\n\t\t\}\n\t\t\}\n"
    r"#endif /\* DOT11N_DRAFT3 \*/\n#endif /\* DOT11_N_SUPPORT \*/\n",
    re.S,
)
PROBE_REPLACEMENT = f"""#endif /* DOT11N_DRAFT3 */
#endif /* DOT11_N_SUPPORT */

		/* 7.3.2.27 Extended Capabilities IE */
		{{
			ULONG TmpLen;
			EXT_CAP_INFO_ELEMENT extCapInfo;
			UCHAR extInfoLen = sizeof(EXT_CAP_INFO_ELEMENT);
			PUCHAR pInfo = (PUCHAR)&extCapInfo;
			UCHAR infoPos;

			NdisZeroMemory(&extCapInfo, extInfoLen);
#if defined(DOT11_N_SUPPORT) && defined(DOT11N_DRAFT3)
			/* P802.11n_D1.10, HT Information Exchange Support */
			if (WMODE_CAP_N(PhyMode) && (pAd->CommonCfg.Channel <= 14) &&
				(pAd->ApCfg.MBSSID[apidx].DesiredHtPhyInfo.bHtEnable) &&
				(pAd->CommonCfg.bBssCoexEnable == TRUE))
				extCapInfo.BssCoexistMgmtSupport = 1;
#endif /* DOT11_N_SUPPORT && DOT11N_DRAFT3 */
#ifdef {FLAG}
			Mt7610BtmExtCap(pAd, apidx, &extCapInfo);
#endif /* {FLAG} */
			for (infoPos = 0; infoPos < extInfoLen && !pInfo[infoPos]; infoPos++)
				;
			if (infoPos < extInfoLen)
			{{
				MakeOutgoingFrame(pOutBuffer+FrameLen, &TmpLen,
								1,			&ExtCapIe,
								1,			&extInfoLen,
								extInfoLen,	&extCapInfo,
								END_OF_ARGS);
				FrameLen += TmpLen;
			}}
		}}
"""


def guarded(code, indent=""):
    return f"#ifdef {FLAG}\n{indent}{code}\n#endif /* {FLAG} */\n"


def replace_once(text, old, new, what):
    if text.count(old) != 1:
        raise SystemExit(f"Unexpected MT7610E source anchor ({what}): {old.strip()[:80]}")
    return text.replace(old, new, 1)


def insert_before(text, anchor, code, what):
    return replace_once(text, anchor, code + anchor, what)


def insert_after(text, anchor, code, what):
    return replace_once(text, anchor, anchor + code, what)


def edits(driver):
    """Yield (path, transform) for each vendor file."""
    def rtmp(text):
        text = insert_before(text, "typedef struct _MULTISSID_STRUCT {\n",
                             guarded('#include "mt7610_btm.h"') + "\n", "rtmp.h include")
        text = insert_before(text, "} MULTISSID_STRUCT, *PMULTISSID_STRUCT;\n",
                             guarded("MT7610_BTM_BSS Btm;", "\t"), "per-BSS state")
        return insert_before(text, "} MAC_TABLE_ENTRY, *PMAC_TABLE_ENTRY;\n",
                             guarded("MT7610_BTM_STA Btm;", "\t"), "per-station state")

    def action(text):
        anchor = "\tStateMachineSetAction(S, ACT_IDLE, MT2_PEER_RM_CATE, (STATE_MACHINE_FUNC)PeerRMAction);\n"
        return insert_after(text, anchor, guarded(
            "StateMachineSetAction(S, ACT_IDLE, MT2_PEER_RESV_10, (STATE_MACHINE_FUNC)Mt7610PeerWnmAction);", "\t"),
            "WNM action registration")

    def profile(text):
        match = re.findall(r"^([ \t]*)/\*NoForwarding\*/\n", text, flags=re.M)
        if len(match) != 1:
            raise SystemExit("Unexpected MT7610E profile reader layout")
        anchor = match[0] + "/*NoForwarding*/\n"
        return insert_before(text, anchor, guarded("Mt7610BtmReadProfile(pAd, tmpbuf, pBuffer);", match[0]),
                             "WNMEnable reader")

    def beacon(text):
        text = replace_once(text, "#if defined(DOT11N_DRAFT3) || defined(DOT11V_WNM_SUPPORT)\n",
                            f"#if defined(DOT11N_DRAFT3) || defined(DOT11V_WNM_SUPPORT) || defined({FLAG})\n",
                            "beacon Extended Capabilities guard")
        return insert_before(text, "\t\tpInfo = (PUCHAR)(&extCapInfo);\n",
                             guarded("Mt7610BtmExtCap(pAd, apidx, &extCapInfo);", "\t\t"),
                             "beacon Extended Capabilities")

    def assoc(text):
        text = insert_before(text, "\t\tpInfo = (PUCHAR)(&extCapInfo);\n",
                             guarded("Mt7610BtmExtCap(pAd, pEntry->apidx, &extCapInfo);", "\t\t"),
                             "association response Extended Capabilities")
        return insert_after(text, "\tpEntry->CapabilityInfo = ie_list->CapabilityInfo;\n", guarded(
            "Mt7610BtmUpdateStation(pAd, pEntry, (const UCHAR *)&ie_list->ExtCapInfo, sizeof(EXT_CAP_INFO_ELEMENT));",
            "\t"), "station BTM capability")

    def sanity(text):
        # BSS Transition is bit 19, so a 3-octet element already carries it. IE_LISTS is zeroed.
        old = ("\t\t\tif (eid_ptr->Len >= sizeof(EXT_CAP_INFO_ELEMENT))\n\t\t\t{\n"
               "\t\t\t\tNdisMoveMemory(&ie_lists->ExtCapInfo, eid_ptr->Octet, sizeof(EXT_CAP_INFO_ELEMENT));\n")
        new = ("\t\t\tif (eid_ptr->Len > 0)\n\t\t\t{\n"
               "\t\t\t\tNdisMoveMemory(&ie_lists->ExtCapInfo, eid_ptr->Octet,\n"
               "\t\t\t\t\t(eid_ptr->Len < sizeof(EXT_CAP_INFO_ELEMENT)) ? eid_ptr->Len : sizeof(EXT_CAP_INFO_ELEMENT));\n")
        return replace_once(text, old, new, "association request Extended Capabilities")

    def probe(text):
        text, count = PROBE_EXT_CAP.subn(lambda match: PROBE_REPLACEMENT, text)
        if count != 1:
            raise SystemExit("Unexpected MT7610E probe response Extended Capabilities block")
        return text

    def commands(text):
        text = insert_after(text, '\t{"DisConnectSta",\t\t\t\tSet_DisConnectSta_Proc},\n', guarded(
            '{"BtmReq",\t\t\t\t\tSet_Mt7610BtmReq_Proc},\n\t{"BtmNeighbor",\t\t\t\tSet_Mt7610BtmNeighbor_Proc},', "\t"),
            "iwpriv set commands")
        return insert_after(text, '\t{"stainfo",\t\t\tShow_MacTable_Proc},\n',
                            guarded('{"BtmInfo",\t\t\tShow_Mt7610Btm_Proc},', "\t"), "iwpriv show command")

    return (
        ("include/rtmp.h", rtmp), ("common/action.c", action), ("common/cmm_profile.c", profile),
        ("ap/ap_connect.c", beacon), ("ap/ap_assoc.c", assoc), ("ap/ap_sanity.c", sanity),
        ("ap/ap_sync.c", probe), ("ap/ap_cfg.c", commands),
    )


def prepare_driver(wireless):
    driver, rules = wireless / "mt7610", wireless / "mt7610_ap/Makefile"
    makefile = rules.read_text(encoding="latin-1")
    if FLAG in makefile or any((driver / folder / name).exists() for name, folder in FILES.items()):
        raise SystemExit("MT7610E 802.11v BTM is already prepared")
    if makefile.count("$(RT_DRV_NAME)-objs += $(RT_DRV_PATH)/common/action.o\n") != 1:
        raise SystemExit("Unexpected MT7610E module Makefile")
    changed = {}
    for relative, transform in edits(driver):
        path = driver / relative
        changed[path] = transform(path.read_text(encoding="latin-1"))
    for path, text in changed.items():
        path.write_text(text, encoding="latin-1", newline="\n")
    for name, folder in FILES.items():
        shutil.copyfile(SOURCES / name, driver / folder / name)
    rules.write_text(makefile.rstrip("\n") + "\n" + MAKE_RULES, encoding="latin-1", newline="\n")
    print(f"MT7610E 802.11v BTM: {len(changed)} driver files hooked, {len(FILES)} sources added")


def verify_driver(wireless):
    """Return a dict of source checks for the image gate."""
    driver = wireless / "mt7610"

    def read(relative):
        try:
            return (driver / relative).read_text(encoding="latin-1")
        except OSError:
            return ""

    def same_as_repository(name, folder):
        try:
            return (driver / folder / name).read_bytes() == (SOURCES / name).read_bytes()
        except OSError:
            return False

    try:
        makefile = (wireless / "mt7610_ap/Makefile").read_text(encoding="latin-1")
    except OSError:
        makefile = ""
    checks = {
        "btm_objects_selected": all(makefile.count(f"$(RT_DRV_PATH)/common/{name}.o") == 1
                                    for name in ("mt7610_btm_frame", "mt7610_btm")),
        "btm_flag_selected": makefile.count(f"EXTRA_CFLAGS += -D{FLAG}") == 1,
        "btm_sources_match_repository": all(same_as_repository(name, folder) for name, folder in FILES.items()),
        "wnm_category_registered": read("common/action.c").count(
            "MT2_PEER_RESV_10, (STATE_MACHINE_FUNC)Mt7610PeerWnmAction") == 1,
        "profile_reads_wnmenable": read("common/cmm_profile.c").count("Mt7610BtmReadProfile(pAd, tmpbuf, pBuffer);") == 1
        and read("common/mt7610_btm.c").count('RTMPGetKeyParameter("WNMEnable"') == 1,
        "beacon_ext_cap": read("ap/ap_connect.c").count("Mt7610BtmExtCap(pAd, apidx, &extCapInfo);") == 1,
        "probe_response_ext_cap": read("ap/ap_sync.c").count("Mt7610BtmExtCap(pAd, apidx, &extCapInfo);") == 1,
        "association_response_ext_cap": read("ap/ap_assoc.c").count("Mt7610BtmExtCap(pAd, pEntry->apidx, &extCapInfo);") == 1,
        "station_capability_recorded": read("ap/ap_assoc.c").count("Mt7610BtmUpdateStation(pAd, pEntry,") == 1,
        "iwpriv_commands": all(read("ap/ap_cfg.c").count(name) == 1
                               for name in ('"BtmReq"', '"BtmNeighbor"', '"BtmInfo"')),
    }
    return checks


def prepare_web(sdk):
    path = sdk / PAGE
    page = path.read_text(encoding="utf-8")
    # WNMEnable drives BTM only: the MT7610E driver has no 802.11k (RRM) code.
    path.write_text(replace_once(page, KV_LABEL, V_LABEL, "5 GHz 802.11k/v label"), encoding="utf-8", newline="")
    print("MT7610E 802.11v BTM: 5 GHz selector labeled 802.11v")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=("driver", "web", "verify"))
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    if args.mode == "driver":
        prepare_driver(args.path)
    elif args.mode == "web":
        prepare_web(args.path)
    else:
        checks = verify_driver(args.path)
        failed = [name for name, ok in checks.items() if not ok]
        print(("FAIL: " + ", ".join(failed)) if failed else "PASS: MT7610E 802.11v BTM hooks present")
        return 1 if failed else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
