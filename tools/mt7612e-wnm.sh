#!/usr/bin/env bash
# Prepare the MT7612E WNM candidate or verify its linked target module.
set -euo pipefail

case "$1" in
    prepare)
        radio="$2/drivers/net/wireless/mediatek"
        makefile="$radio/mt76x2_ap/Makefile"
        grep -Fxq 'obj-$(CONFIG_MT76X2_AP) += $(RT_DRV_NAME).o' "$makefile"
        test -s "$radio/mt76x2/common/wnm.c"
        test -s "$radio/mt76x2/common/wnm_tlv.c"
        if grep -Eq 'DOT11V_WNM_SUPPORT|wnm(_tlv)?[.]o' "$makefile"; then
            echo "MT7612E WNM Makefile already contains WNM settings" >&2
            exit 1
        fi
        for symbol in WNM_ReadParametersFromFile WNM_Action; do
            if ! grep -ERq --include='*.c' "^(VOID|void)[[:space:]]+${symbol}[[:space:]]*[(]" "$radio/mt76x2"; then
                echo "SDK audit: no definition found for $symbol" >&2
            fi
        done
        python3 - "$radio/mt76x2/include/rtmp.h" <<'PYTHON'
import sys
from pathlib import Path

path = Path(sys.argv[1])
source = path.read_text()
decl = "typedef struct _RTMP_ADAPTER RTMP_ADAPTER;\ntypedef struct _RTMP_ADAPTER *PRTMP_ADAPTER;\n"
include = '#ifdef DOT11V_WNM_SUPPORT\n#include "wnm_cmm.h"\n'
if source.count(decl) != 1 or source.count(include) != 1 or source.index(decl) < source.index(include):
    raise SystemExit("Unexpected MT7612E WNM header layout")
path.write_text(source.replace(decl, "", 1).replace(include, decl + "\n" + include, 1))
PYTHON
        python3 - "$radio/mt76x2" <<'PYTHON'
import re
import sys
from pathlib import Path

driver = Path(sys.argv[1])
header = driver / "include/wnm.h"
text = header.read_text()
# These declarations name types absent from this SDK and have no C users.
entry_table = driver / "mgmt/mgmt_entrytb.c"
entry_source = entry_table.read_text()
cleanup = "\t\t\tDeleteDMSEntry(pAd, pEntry);\n"
if entry_source.count(cleanup) != 1:
    raise SystemExit("Unexpected MT7612E DMS station cleanup")
entry_table.write_text(entry_source.replace(cleanup, "", 1))
unused = (
    "DeleteDMSEntry", "DeleteTFSID",
    "WNM_InsertFMSStSubEelment", "InsertFMSRspSubElement", "InsertDMSReqElement",
    "WNM_InsertDMS", "WNM_InsertFMSReqSubEelment", "InsertFMSReqElement",
    "WNM_InsertTFSReqSubEelment", "InsertTFSReqElement", "WNM_InsertSleepModeEelment",
)
calls = re.compile(r"\b(?:" + "|".join(unused) + r")\s*\(")
for path in driver.rglob("*.c"):
    if path == driver / "common/wnm_tlv.c":
        functions = re.findall(r"^VOID (\w+)\(", path.read_text(), flags=re.M)
        if functions != ["InsertDMSReqElement", "WNM_InsertDMS"]:
            raise SystemExit("Unexpected contents in MT7612E DMS-only source")
        continue
    if calls.search(path.read_text(errors="replace")):
        raise SystemExit(f"Unexpected caller for legacy WNM declarations in {path}")
for name in unused:
    text, count = re.subn(r"^(?:VOID|BOOLEAN) " + name + r"\([^;]+;\n", "", text, flags=re.M)
    if count != 1:
        raise SystemExit(f"Unexpected legacy WNM declaration: {name}")
header.write_text(text)

# The pinned SDK has no implementations for these legacy DMS/ioctl hooks.
for filename, pattern, expected in (
    ("ap/ap.c", r"^\tDMSTable_Release\(pAd\);\n", 2),
    ("ate/common/rt_ate.c", r"^\tDMSTable_Release\(pAd\);\n", 1),
    ("ap/ap_cfg.c", r'^\t\{"(?:WNMTransMantREQ|APWNMDMSShow)",[^\n]+\n', 2),
):
    path = driver / filename
    source, count = re.subn(pattern, "", path.read_text(), flags=re.M)
    if count != expected:
        raise SystemExit(f"Unexpected legacy WNM hooks in {filename}")
    path.write_text(source)

path = driver / "ap/ap_data.c"
source = path.read_text()
# BTM does not use Directed Multicast Service. Keep the existing TX path.
dms_block = re.compile(
    r"^#ifdef DOT11V_WNM_SUPPORT[ \t]*\n"
    r"\t\tif \(DMSPktInfoQuery[^\n]+\n"
    r"\t\t\{\n\t\t\treturn NDIS_STATUS_FAILURE;\n\t\t\}\n"
    r"^#endif /\* DOT11V_WNM_SUPPORT \*/\n", re.M
)
source, count = dms_block.subn("", source)
if count != 1:
    raise SystemExit("Unexpected MT7612E DMS transmit hook")
path.write_text(source)

path = driver / "include/rtmp_def.h"
source = path.read_text()
anchor = "#ifdef DOT11Z_TDLS_SUPPORT\n#define CATEGORY_TDLS"
category = "#define CATEGORY_WNM 10\n"
if source.count(anchor) != 1 or source.count(category) != 1:
    raise SystemExit("Unexpected MT7612E action category definitions")
path.write_text(source.replace(category, "", 1).replace(anchor, category + anchor, 1))

path = driver / "common/wnm.c"
source = path.read_text()
for handler, field, minimum, old_length in (
    ("ReceiveBTMQuery", "BTM_QUERY", 1, r"\tVarLen = \*\(WNMFrame->u.BTM_QUERY.Variable \+ 2\);\s*\n\tVarLen \+= 3;"),
    ("ReceiveBTMRsp", "BTM_RSP", 2, r"\tVarLen = 2;.*?\tVarLen \+= 2;"),
):
    start = source.index("static VOID " + handler + "(")
    end = source.index("\n}", start)
    body = source[start:end]
    body, count = re.subn(old_length, "", body, count=1, flags=re.S)
    guard_at = '\tprintk("%s\\n", __FUNCTION__);'
    if count != 1 or body.count(guard_at) != 1:
        raise SystemExit(f"Unexpected MT7612E {handler} body")
    guard = (
        f"\tconst ULONG variable_offset = offsetof(WNM_FRAME, u.{field}.Variable);\n"
        f"\tif (Elem->MsgLen < variable_offset + {minimum} || Elem->MsgLen > sizeof(Elem->Msg))\n"
        "\t\treturn;\n"
        "\tVarLen = Elem->MsgLen - variable_offset;\n\n"
    )
    source = source[:start] + body.replace(guard_at, guard + guard_at, 1) + source[end:]
marker = "VOID WNMCtrlInit(IN PRTMP_ADAPTER pAd)"
if source.count(marker) != 1 or re.search(r"^void WNM_ReadParametersFromFile\(", source, re.M):
    raise SystemExit("Unexpected MT7612E WNM profile layout")
profile = """#ifdef DOT11V_WNM_SUPPORT
void WNM_ReadParametersFromFile(IN PRTMP_ADAPTER pAd, PSTRING tmpbuf, PSTRING buffer)
{
#ifdef CONFIG_AP_SUPPORT
    unsigned int index;
    unsigned int count = pAd->ApCfg.BssidNum;
    char *cursor = NULL;
    unsigned int value_size;

    if (count > ARRAY_SIZE(pAd->ApCfg.MBSSID))
        count = ARRAY_SIZE(pAd->ApCfg.MBSSID);
    value_size = 2 * count + 1;
    /* RC writes WNMEnable=<main>;<guest> from wl_HT_80211KV, as for MT7603.
       The SDK reader can fill the destination without a terminating NUL. */
    if (count && RTMPGetKeyParameter("WNMEnable", tmpbuf, value_size, buffer, TRUE) &&
        strnlen(tmpbuf, value_size) < value_size)
        cursor = tmpbuf;

    for (index = 0; index < count; index++) {
        const char *entry = strsep(&cursor, ";");

        pAd->ApCfg.MBSSID[index].WnmCfg.bDot11vWNM_BSSEnable =
            entry && entry[0] == '1' && entry[1] == '\\0';
    }
#endif
}
#endif

"""
action = """#ifdef DOT11V_WNM_SUPPORT
VOID WNM_Action(IN PRTMP_ADAPTER pAd, IN MLME_QUEUE_ELEM *Elem)
{
#ifdef CONFIG_AP_SUPPORT
    const WNM_FRAME *frame = (const WNM_FRAME *)Elem->Msg;
    unsigned int index;
    unsigned int count = pAd->ApCfg.BssidNum;
    UCHAR action;

    if (Elem->MsgLen < offsetof(WNM_FRAME, u.BTM_QUERY.Variable) ||
        Elem->MsgLen > sizeof(Elem->Msg) || frame->Category != CATEGORY_WNM)
        return;

    action = frame->u.BTM_QUERY.Action;
    if (action != BSS_TRANSITION_QUERY && action != BSS_TRANSITION_RSP)
        return;

    if (count > ARRAY_SIZE(pAd->ApCfg.MBSSID))
        count = ARRAY_SIZE(pAd->ApCfg.MBSSID);
    for (index = 0; index < count; index++) {
        if (MAC_ADDR_EQUAL(frame->Hdr.Addr3, pAd->ApCfg.MBSSID[index].wdev.bssid)) {
            if (IS_BSS_TRANSIT_MANMT_SUPPORT(pAd, index))
                PeerWNMAction(pAd, Elem);
            return;
        }
    }
#endif
}
#endif

"""
path.write_text(source.replace(marker, profile + action + marker, 1))

path = driver / "common/action.c"
source = path.read_text()
registration = "WNM_CATEGORY_BSS_TRANSITION, (STATE_MACHINE_FUNC)WNM_Action"
if source.count(registration) != 1:
    raise SystemExit("Unexpected MT7612E action table")
path.write_text(source.replace(registration, "CATEGORY_WNM, (STATE_MACHINE_FUNC)WNM_Action", 1))

PYTHON
        cat >> "$makefile" <<'MAKE'

# MT7612E 802.11v candidate: match vendor WNM selection.
$(RT_DRV_NAME)-objs += $(RT_DRV_PATH)/common/wnm.o
EXTRA_CFLAGS += -DDOT11V_WNM_SUPPORT -DCONFIG_DOT11V_WNM
MAKE
        ;;
    verify)
        symbols="$("$2" "$3")"
        for symbol in WNM_ReadParametersFromFile WNM_Action WNMCtrlInit PeerWNMAction; do
            if ! grep -Eq "[[:space:]][Tt][[:space:]]${symbol}$" <<< "$symbols"; then
                echo "Missing defined MT7612E WNM code in $3: $symbol" >&2
                exit 1
            fi
        done
        echo "PASS: MT7612E WNM profile and action handlers linked in $3"
        ;;
    *) echo "Usage: $0 prepare KERNEL | verify NM MODULE" >&2; exit 2 ;;
esac
