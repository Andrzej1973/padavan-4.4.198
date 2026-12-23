/* SPDX-License-Identifier: GPL-2.0-only */
/*
 * MT7610E 802.11v BSS Transition Management (BTM) for the AP driver.
 *
 * Original implementation for the Padavan 4.4.198 SNR-CPE-ME1 port.  It uses
 * only the driver's public MLME helpers (MacTableLookup, ActHeaderInit,
 * MakeOutgoingFrame, MiniportMMRequest) and contains no vendor WNM code.
 * Frame layout and parsing live in mt7610_btm_frame.c.
 *
 * Implemented:
 *   - per-BSS enable from the WNMEnable=<main>;<guest> profile record;
 *   - Extended Capabilities bit 19 in Beacon, Probe Response and
 *     (Re)Association Response of an enabled BSS;
 *   - station BTM capability from its (Re)Association Request;
 *   - BTM Query -> BTM Request with the Query's dialog token and the BSS
 *     neighbor list as the preferred candidate list;
 *   - BTM Response parsing, per-station status, target BSSID and log;
 *   - iwpriv: set BtmReq=, set BtmNeighbor=, show BtmInfo.
 * The AP never sets Disassociation Imminent or BSS Termination Included,
 * because this driver has no timer that would enforce them.
 */
#include "rt_config.h"
#include "mt7610_btm_frame.h"

#if MT2_PEER_RESV_10 != MT7610_BTM_CATEGORY_WNM
#error "The WNM action category must use action state machine slot 10"
#endif

static MULTISSID_STRUCT *btm_bss(RTMP_ADAPTER *pAd, UCHAR apidx)
{
	if (apidx >= pAd->ApCfg.BssidNum || apidx >= HW_BEACON_MAX_NUM)
		return NULL;
	return &pAd->ApCfg.MBSSID[apidx];
}

static BOOLEAN btm_bss_enabled(RTMP_ADAPTER *pAd, UCHAR apidx)
{
	MULTISSID_STRUCT *bss = btm_bss(pAd, apidx);

	return bss && bss->Btm.Enable;
}

VOID Mt7610BtmReadProfile(RTMP_ADAPTER *pAd, PSTRING tmpbuf, PSTRING buffer)
{
	UCHAR index;
	PSTRING value;

	for (index = 0; index < HW_BEACON_MAX_NUM; index++)
		pAd->ApCfg.MBSSID[index].Btm.Enable = FALSE;

	/* RC writes WNMEnable=<main>;<guest> from wl_HT_80211KV.  The SDK reader
	   does not terminate a value that fills the destination. */
	if (!RTMPGetKeyParameter("WNMEnable", tmpbuf, 31, buffer, TRUE))
		return;
	tmpbuf[31] = '\0';

	for (index = 0, value = rstrtok(tmpbuf, ";");
	     value && index < pAd->ApCfg.BssidNum && index < HW_BEACON_MAX_NUM;
	     value = rstrtok(NULL, ";"), index++) {
		pAd->ApCfg.MBSSID[index].Btm.Enable = strcmp(value, "1") == 0;
		DBGPRINT(RT_DEBUG_TRACE, ("I/F(ra%d) WNMEnable (802.11v BTM)=%d\n",
					  index, pAd->ApCfg.MBSSID[index].Btm.Enable));
	}
}

VOID Mt7610BtmExtCap(RTMP_ADAPTER *pAd, UCHAR apidx, EXT_CAP_INFO_ELEMENT *pExtCap)
{
	if (btm_bss_enabled(pAd, apidx))
		((UCHAR *)pExtCap)[MT7610_BTM_EXT_CAP_OCTET] |= MT7610_BTM_EXT_CAP_MASK;
}

VOID Mt7610BtmUpdateStation(RTMP_ADAPTER *pAd, MAC_TABLE_ENTRY *pEntry,
			    const UCHAR *pExtCap, UCHAR ExtCapLen)
{
	pEntry->Btm.Capable = mt7610_btm_ext_cap_has_btm(pExtCap, ExtCapLen) ? TRUE : FALSE;
}

static UCHAR btm_next_token(MT7610_BTM_BSS *btm)
{
	if (++btm->DialogToken == 0)
		btm->DialogToken = 1;
	return btm->DialogToken;
}

/* Send a BTM Request from the station's BSS.  target, when given, is listed first. */
static BOOLEAN btm_send_request(RTMP_ADAPTER *pAd, MAC_TABLE_ENTRY *pEntry, UCHAR token,
				const struct mt7610_btm_candidate *target)
{
	struct mt7610_btm_candidate list[MT7610_BTM_MAX_CANDIDATES];
	MULTISSID_STRUCT *bss = btm_bss(pAd, pEntry->apidx);
	unsigned int count = 0, index;
	HEADER_802_11 header;
	PUCHAR buffer = NULL;
	ULONG header_len = 0;
	size_t body_len;

	if (!bss)
		return FALSE;
	if (target)
		list[count++] = *target;
	NdisAcquireSpinLock(&pAd->MacTabLock);
	for (index = 0; index < bss->Btm.NeighborNum && index < MT7610_BTM_MAX_NEIGHBORS &&
	     count < MT7610_BTM_MAX_CANDIDATES; index++) {
		const MT7610_BTM_NEIGHBOR *neighbor = &bss->Btm.Neighbor[index];

		if (target && MAC_ADDR_EQUAL(neighbor->Bssid, target->bssid))
			continue;
		NdisMoveMemory(list[count].bssid, neighbor->Bssid, MAC_ADDR_LEN);
		list[count].op_class = neighbor->OpClass;
		list[count].channel = neighbor->Channel;
		list[count].phy_type = neighbor->PhyType;
		list[count].preference = neighbor->Preference;
		count++;
	}
	NdisReleaseSpinLock(&pAd->MacTabLock);

	if (MlmeAllocateMemory(pAd, &buffer) != NDIS_STATUS_SUCCESS || !buffer)
		return FALSE;
	ActHeaderInit(pAd, &header, pEntry->Addr, bss->Bssid, bss->Bssid);
	MakeOutgoingFrame(buffer, &header_len, sizeof(HEADER_802_11), &header, END_OF_ARGS);
	/* A target from BtmReq makes the list abridged: other BSSs are not preferred. */
	body_len = mt7610_btm_build_request(buffer + header_len, MGMT_DMA_BUFFER_SIZE - header_len, token,
					    target ? MT7610_BTM_MODE_ABRIDGED : 0,
					    MT7610_BTM_VALIDITY_TBTT, list, count);
	if (!body_len) {
		MlmeFreeMemory(pAd, buffer);
		return FALSE;
	}
	MiniportMMRequest(pAd, QID_AC_BE, buffer, header_len + body_len);
	MlmeFreeMemory(pAd, buffer);
	pEntry->Btm.RequestToken = token;
	pEntry->Btm.RequestCount++;
	return TRUE;
}

VOID Mt7610PeerWnmAction(RTMP_ADAPTER *pAd, MLME_QUEUE_ELEM *Elem)
{
	PHEADER_802_11 header = (PHEADER_802_11)Elem->Msg;
	struct mt7610_btm_rx rx;
	MAC_TABLE_ENTRY *pEntry;
	MULTISSID_STRUCT *bss;

	if (Elem->MsgLen <= LENGTH_802_11 || Elem->MsgLen > sizeof(Elem->Msg))
		return;
	/* Protected management frames are not supported by this driver. */
	if (header->FC.Wep)
		return;
	if (mt7610_btm_parse(Elem->Msg + LENGTH_802_11, Elem->MsgLen - LENGTH_802_11, &rx))
		return;

	pEntry = MacTableLookup(pAd, header->Addr2);
	if (!pEntry || !IS_ENTRY_CLIENT(pEntry) || pEntry->Sst != SST_ASSOC)
		return;
	bss = btm_bss(pAd, pEntry->apidx);
	if (!bss || !bss->Btm.Enable ||
	    !MAC_ADDR_EQUAL(header->Addr1, bss->Bssid) || !MAC_ADDR_EQUAL(header->Addr3, bss->Bssid))
		return;

	if (rx.action == MT7610_BTM_ACTION_QUERY) {
		pEntry->Btm.QueryCount++;
		/* 11.11.10.3: answer with a Request that echoes the Query token. */
		if (!btm_send_request(pAd, pEntry, rx.token, NULL))
			DBGPRINT(RT_DEBUG_ERROR, ("802.11v: BTM Request to %02x:%02x:%02x:%02x:%02x:%02x failed\n",
						  PRINT_MAC(pEntry->Addr)));
		else if (printk_ratelimit())
			printk(KERN_INFO "mt7610 802.11v: BTM Query from %02x:%02x:%02x:%02x:%02x:%02x on ra%d "
			       "(token %u, reason %u); sent Request with %u candidate(s)\n",
			       PRINT_MAC(pEntry->Addr), pEntry->apidx, rx.token, rx.reason, bss->Btm.NeighborNum);
		return;
	}

	pEntry->Btm.ResponseCount++;
	pEntry->Btm.LastToken = rx.token;
	pEntry->Btm.LastStatus = rx.status;
	pEntry->Btm.HasTarget = rx.has_target;
	if (rx.has_target)
		NdisMoveMemory(pEntry->Btm.LastTarget, rx.target, MAC_ADDR_LEN);
	if (printk_ratelimit()) {
		if (rx.has_target)
			printk(KERN_INFO "mt7610 802.11v: BTM Response from %02x:%02x:%02x:%02x:%02x:%02x "
			       "(token %u%s): %s, target %02x:%02x:%02x:%02x:%02x:%02x\n",
			       PRINT_MAC(pEntry->Addr), rx.token,
			       rx.token == pEntry->Btm.RequestToken ? "" : ", unmatched",
			       mt7610_btm_status_text(rx.status), PRINT_MAC(rx.target));
		else
			printk(KERN_INFO "mt7610 802.11v: BTM Response from %02x:%02x:%02x:%02x:%02x:%02x "
			       "(token %u%s): status %u, %s\n",
			       PRINT_MAC(pEntry->Addr), rx.token,
			       rx.token == pEntry->Btm.RequestToken ? "" : ", unmatched",
			       rx.status, mt7610_btm_status_text(rx.status));
	}
}

/* iwpriv raiX set BtmReq=<sta>[-<bssid>-<channel>[-<preference>]] */
INT Set_Mt7610BtmReq_Proc(RTMP_ADAPTER *pAd, PSTRING arg)
{
	struct mt7610_btm_command command;
	MAC_TABLE_ENTRY *pEntry;
	MULTISSID_STRUCT *bss;

	if (mt7610_btm_parse_command(arg, 1, &command))
		return FALSE;
	pEntry = MacTableLookup(pAd, command.station);
	if (!pEntry || !IS_ENTRY_CLIENT(pEntry) || pEntry->Sst != SST_ASSOC) {
		printk(KERN_INFO "mt7610 802.11v: BtmReq: station is not associated\n");
		return FALSE;
	}
	bss = btm_bss(pAd, pEntry->apidx);
	if (!bss || !bss->Btm.Enable) {
		printk(KERN_INFO "mt7610 802.11v: BtmReq: BTM is disabled on ra%d\n", pEntry->apidx);
		return FALSE;
	}
	/* 11.11.10.3: send unsolicited Requests only to stations that support BTM. */
	if (!pEntry->Btm.Capable) {
		printk(KERN_INFO "mt7610 802.11v: BtmReq: station did not advertise BSS Transition\n");
		return FALSE;
	}
	if (!btm_send_request(pAd, pEntry, btm_next_token(&bss->Btm),
			      command.has_target ? &command.target : NULL))
		return FALSE;
	printk(KERN_INFO "mt7610 802.11v: BTM Request to %02x:%02x:%02x:%02x:%02x:%02x on ra%d (token %u)\n",
	       PRINT_MAC(pEntry->Addr), pEntry->apidx, pEntry->Btm.RequestToken);
	return TRUE;
}

/* iwpriv raiX set BtmNeighbor=<bssid>-<channel>[-<preference>] | clear */
INT Set_Mt7610BtmNeighbor_Proc(RTMP_ADAPTER *pAd, PSTRING arg)
{
	POS_COOKIE pObj = (POS_COOKIE)pAd->OS_Cookie;
	struct mt7610_btm_command command;
	MULTISSID_STRUCT *bss;
	MT7610_BTM_NEIGHBOR *slot = NULL;
	UCHAR index;

	if (pObj->ioctl_if_type != INT_MAIN && pObj->ioctl_if_type != INT_MBSSID)
		return FALSE;
	bss = btm_bss(pAd, (UCHAR)pObj->ioctl_if);
	if (!bss || !arg)
		return FALSE;

	if (strcmp(arg, "clear") == 0) {
		NdisAcquireSpinLock(&pAd->MacTabLock);
		bss->Btm.NeighborNum = 0;
		NdisReleaseSpinLock(&pAd->MacTabLock);
		return TRUE;
	}
	if (mt7610_btm_parse_command(arg, 0, &command) ||
	    MAC_ADDR_EQUAL(command.target.bssid, bss->Bssid))
		return FALSE;

	NdisAcquireSpinLock(&pAd->MacTabLock);
	for (index = 0; index < bss->Btm.NeighborNum; index++)
		if (MAC_ADDR_EQUAL(bss->Btm.Neighbor[index].Bssid, command.target.bssid))
			slot = &bss->Btm.Neighbor[index];
	if (!slot && bss->Btm.NeighborNum < MT7610_BTM_MAX_NEIGHBORS)
		slot = &bss->Btm.Neighbor[bss->Btm.NeighborNum++];
	if (slot) {
		NdisMoveMemory(slot->Bssid, command.target.bssid, MAC_ADDR_LEN);
		slot->OpClass = command.target.op_class;
		slot->Channel = command.target.channel;
		slot->PhyType = command.target.phy_type;
		slot->Preference = command.target.preference;
	}
	NdisReleaseSpinLock(&pAd->MacTabLock);
	return slot ? TRUE : FALSE;
}

/* iwpriv raiX show BtmInfo */
INT Show_Mt7610Btm_Proc(RTMP_ADAPTER *pAd, PSTRING arg)
{
	MT7610_BTM_NEIGHBOR neighbors[MT7610_BTM_MAX_NEIGHBORS];
	UCHAR apidx, count, index;
	UINT wcid;

	for (apidx = 0; apidx < pAd->ApCfg.BssidNum && apidx < HW_BEACON_MAX_NUM; apidx++) {
		MULTISSID_STRUCT *bss = &pAd->ApCfg.MBSSID[apidx];

		NdisAcquireSpinLock(&pAd->MacTabLock);
		count = bss->Btm.NeighborNum;
		if (count > MT7610_BTM_MAX_NEIGHBORS)
			count = MT7610_BTM_MAX_NEIGHBORS;
		NdisMoveMemory(neighbors, bss->Btm.Neighbor, sizeof(neighbors[0]) * count);
		NdisReleaseSpinLock(&pAd->MacTabLock);

		printk("ra%d: 802.11v BTM %s, %u neighbor(s)\n", apidx,
		       bss->Btm.Enable ? "enabled" : "disabled", count);
		for (index = 0; index < count; index++)
			printk("  neighbor %02x:%02x:%02x:%02x:%02x:%02x class %u channel %u phy %u preference %u\n",
			       PRINT_MAC(neighbors[index].Bssid), neighbors[index].OpClass, neighbors[index].Channel,
			       neighbors[index].PhyType, neighbors[index].Preference);
	}
	for (wcid = 1; wcid < MAX_LEN_OF_MAC_TABLE; wcid++) {
		MAC_TABLE_ENTRY *pEntry = &pAd->MacTab.Content[wcid];

		if (!IS_ENTRY_CLIENT(pEntry) || pEntry->Sst != SST_ASSOC)
			continue;
		printk("  sta %02x:%02x:%02x:%02x:%02x:%02x ra%d capable %d queries %lu requests %lu responses %lu",
		       PRINT_MAC(pEntry->Addr), pEntry->apidx, pEntry->Btm.Capable,
		       pEntry->Btm.QueryCount, pEntry->Btm.RequestCount, pEntry->Btm.ResponseCount);
		if (pEntry->Btm.ResponseCount)
			printk(" last token %u status %u (%s)", pEntry->Btm.LastToken, pEntry->Btm.LastStatus,
			       mt7610_btm_status_text(pEntry->Btm.LastStatus));
		if (pEntry->Btm.HasTarget)
			printk(" target %02x:%02x:%02x:%02x:%02x:%02x", PRINT_MAC(pEntry->Btm.LastTarget));
		printk("\n");
	}
	return TRUE;
}
