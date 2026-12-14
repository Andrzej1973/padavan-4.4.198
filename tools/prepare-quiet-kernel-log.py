#!/usr/bin/env python3
"""Keep driver debug chatter out of the WR1200JS system log.

Found on #1694 with `wr1200js-readonly.ps1 log-noise`. The 5 GHz driver
(mt76x2) prints several per-client and per-aggregation messages at
RT_DEBUG_OFF, which means "always". The 2.4 GHz driver (mt76x3) prints the
same messages at RT_DEBUG_TRACE, which the default RT_DEBUG_ERROR level
hides. They move to RT_DEBUG_TRACE here; `iwpriv rai0 set Debug=3` still
shows them. Driver behaviour is unchanged: only the print level moves.

The 2.4 GHz driver is not edited here: the isolated IoT candidate merge
(tools/iot/assemble-peer-prepared-candidate.py) accepts only reviewed
overlaps with the prepared mt76x3 tree.

Kept on purpose:
- `MIC Different in pairwise msg`: a client tried a wrong Wi-Fi password.
- `mtk_pong_hqos_handler:drop`: hardware NAT really dropped a packet.
- `assert Aid == Wcid failed` (mt76x3 ap_assoc.c): not explained yet.

rc also loads nf_conntrack_proto_gre at every firewall start, not only with
PPTP passthrough. Without it the generic tracker refuses GRE (protocol 47),
logs "generic helper won't handle protocol 47" once per boot, and the
untracked packets fall into the INVALID drop rules.

Every edit needs its exact upstream text the expected number of times;
anything else fails the build. Run from the padavan-4.4 source root.
"""
import argparse
from pathlib import Path

MT76X2 = 'trunk/linux-4.4.x/drivers/net/wireless/mediatek/mt76x2/'


def level(text, old='RT_DEBUG_OFF', new='RT_DEBUG_TRACE'):
    """One print statement: the same text with only its level moved."""
    return (text, text.replace(old, new, 1))


EDITS = {
    MT76X2 + 'common/ba_action.c': [
        level('DBGPRINT(RT_DEBUG_OFF, ("%x, flush one!\\n", pBAEntry->LastIndSeq));'),
        level('DBGPRINT(RT_DEBUG_OFF, ("Start Seq = %08x\\n",  pFrame->BaStartSeq.field.StartSeq));'),
        level('DBGPRINT(RT_DEBUG_OFF, ("Rcv Wcid(%d) AddBAReq\\n", Elem->Wcid));'),
    ],
    MT76X2 + 'common/cmm_wpa.c': [
        level('DBGPRINT(RT_DEBUG_OFF, ("Receive EAPoL-Key frame from STA %02X-%02X-%02X-%02X-%02X-%02X wcid(%d)\\n", PRINT_MAC(pEntry->Addr), pEntry->wcid));'),
        level('DBGPRINT(RT_DEBUG_OFF, ("%s: CliIdx == 0xFF  pHeader->Addr2(%02X-%02X-%02X-%02X-%02X-%02X) !!!\\n",'),
        # Three places, one text each for WPA2 (twice) and WPA1.
        level('DBGPRINT(RT_DEBUG_OFF, ("AP SETKEYS DONE - WPA2, AuthMode(%d)=%s, WepStatus(%d)=%s, GroupWepStatus(%d)=%s\\n\\n", ') + (2,),
        level('DBGPRINT(RT_DEBUG_OFF, ("AP SETKEYS DONE - WPA1, AuthMode(%d)=%s, WepStatus(%d)=%s, GroupWepStatus(%d)=%s\\n\\n", '),
    ],
    MT76X2 + 'ap/ap_assoc.c': [
        level('DBGPRINT(RT_DEBUG_OFF, ("%s(): Peer\'s PhyCap=>Mode:%s, BW:%s\\n", '),
    ],
    # Empty WEP key slots are normal with WPA2; not an error.
    MT76X2 + 'common/cmm_profile.c': [
        level('DBGPRINT(RT_DEBUG_ERROR, ("Key%dStr is Invalid key length(%ld) or Type(%ld)\\n", ',
              'RT_DEBUG_ERROR'),
    ],
    # Channels 169-173 from the channel list have no TX power group.
    MT76X2 + 'chips/mt76x2.c': [
        level('DBGPRINT(RT_DEBUG_ERROR, ("%s:illegal channel (%d)\\n", __FUNCTION__, channel));',
              'RT_DEBUG_ERROR'),
    ],
    'trunk/user/rc/net.c': [
        ('\tif (needed_pptp)\n\t{\n\t\tmodule_smart_load("nf_conntrack_pptp", NULL);',
         '\t/* GRE (protocol 47) is tracked even without PPTP passthrough. The\n'
         '\t * generic tracker refuses it, warns once per boot and leaves the\n'
         '\t * packets to the INVALID drop rules. */\n'
         '\tmodule_smart_load("nf_conntrack_proto_gre", NULL);\n\n'
         '\tif (needed_pptp)\n\t{\n\t\tmodule_smart_load("nf_conntrack_pptp", NULL);'),
    ],
}


def apply(root):
    changed = 0
    for relative, edits in EDITS.items():
        path = root / relative
        data = path.read_bytes()
        for edit in edits:
            old, new = edit[0].encode(), edit[1].encode()
            expected = edit[2] if len(edit) > 2 else 1
            found = data.count(old)
            if found != expected:
                raise SystemExit(f'{relative}: expected {expected} of {edit[0][:70]!r}, found {found}; '
                                 'fresh upstream source required')
            data = data.replace(old, new)
            changed += expected
        path.write_bytes(data)
    print(f'Quiet kernel log: {changed} driver/rc lines in {len(EDITS)} files')


def check(root):
    """Prove every edit applied: no old text left, every new text present."""
    for relative, edits in EDITS.items():
        data = (root / relative).read_bytes()
        for edit in edits:
            stale = edit[0] not in edit[1] and data.count(edit[0].encode())
            if stale or not data.count(edit[1].encode()):
                raise SystemExit(f'{relative}: edit not applied: {edit[0][:70]!r}')
    print('PASS quiet kernel log edits present')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    (check if args.check else apply)(args.root)


if __name__ == '__main__':
    main()
