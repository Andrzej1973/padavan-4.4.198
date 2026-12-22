#!/usr/bin/env python3
"""Add correlated idle checks and grant queries to the pinned MT7610E donor."""

import argparse
import hashlib
from pathlib import Path

DONOR_SHA256 = "5bc6f179cf0b8845b04d8f16e314736ce584c4d9372a44e380f8bd4df5c8467a"
ANCHOR = "\t\tcase CLI_ADD:"
QUERY = '''        case 0x70: {
            BNDSTRG_MSG response = { 0 };

            if (msg->bAuthCheck >= BND_STRG_MAX_TABLE_SIZE || !msg->Time)
                break;
            response.Action = 0x71;
            response.bAuthCheck = msg->bAuthCheck;
            response.Time = msg->Time;
            COPY_MAC_ADDR(response.Addr, msg->Addr);
            response.RssiCheck = 2;
            if (MacTableLookup(pAd, msg->Addr)) {
                response.RssiCheck = 1;
            } else if (table->Ops && table->Ops->TableLookup && table->Ops->TableEntryDel) {
                /* Remove only a steering record; never disconnect a station. */
                if (!table->Ops->TableLookup(table, msg->Addr) ||
                    table->Ops->TableEntryDel(table, msg->Addr, 0xFF) == BND_STRG_SUCCESS)
                    response.RssiCheck = 0;
            }
            D_BndStrgSendMsg(pAd, &response);
            break;
        }
        case 0x72: {
            BNDSTRG_MSG response = { 0 };

            /* This extension uses bAuthCheck for the slot and RssiCheck for status. */
            if (msg->bAuthCheck >= BND_STRG_MAX_TABLE_SIZE || !msg->Time)
                break;
            response.Action = 0x73;
            response.bAuthCheck = msg->bAuthCheck;
            response.Time = msg->Time;
            COPY_MAC_ADDR(response.Addr, msg->Addr);
            response.RssiCheck = 2;
            if (table->Ops && table->Ops->TableLookup)
                response.RssiCheck = table->Ops->TableLookup(table, msg->Addr) ? 1 : 0;
            D_BndStrgSendMsg(pAd, &response);
            break;
        }
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("driver", type=Path)
    args = parser.parse_args()
    path = args.driver / "ap/ap_band_steering.c"
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DONOR_SHA256:
        raise SystemExit("Unexpected MT7610E Band Steering donor source")
    text = raw.decode("utf-8")
    if text.count(ANCHOR) != 1:
        raise SystemExit("MT7610E grant insertion anchor changed")
    handler = "static VOID D_MsgHandle("
    if text.count(handler) != 1:
        raise SystemExit("MT7610E handler declaration changed")
    abi = """typedef char wr_mt7610_message_abi[
        sizeof(BNDSTRG_MSG) == 24 &&
        __builtin_offsetof(BNDSTRG_MSG, Action) == 0 &&
        __builtin_offsetof(BNDSTRG_MSG, OnOff) == 1 &&
        __builtin_offsetof(BNDSTRG_MSG, RssiCheck) == 8 &&
        __builtin_offsetof(BNDSTRG_MSG, bAuthCheck) == 10 &&
        __builtin_offsetof(BNDSTRG_MSG, Time) == 12 &&
        __builtin_offsetof(BNDSTRG_MSG, Addr) == 16 ? 1 : -1];

"""
    text = text.replace(handler, abi + handler, 1)
    path.write_text(text.replace(ANCHOR, QUERY + ANCHOR, 1))


if __name__ == "__main__":
    main()
