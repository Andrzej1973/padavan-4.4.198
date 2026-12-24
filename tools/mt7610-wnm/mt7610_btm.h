/* SPDX-License-Identifier: GPL-2.0-only */
/*
 * MT7610E 802.11v BSS Transition Management: driver state and hooks.
 * Original implementation for the Padavan 4.4.198 SNR-CPE-ME1 port.
 * tools/prepare-mt7610-wnm.py includes this header from rtmp.h before
 * MULTISSID_STRUCT, so it may only use basic driver types here.
 */
#ifndef MT7610_BTM_H
#define MT7610_BTM_H

#define MT7610_BTM_MAX_NEIGHBORS	6
/* Candidate list validity in beacon intervals (about 10 s at 100 TU). */
#define MT7610_BTM_VALIDITY_TBTT	100

typedef struct _MT7610_BTM_NEIGHBOR {
	UCHAR Bssid[MAC_ADDR_LEN];
	UCHAR OpClass;
	UCHAR Channel;
	UCHAR PhyType;
	UCHAR Preference;
} MT7610_BTM_NEIGHBOR;

/* Per BSS; Enable comes from the WNMEnable profile record. */
typedef struct _MT7610_BTM_BSS {
	BOOLEAN Enable;
	UCHAR DialogToken;
	UCHAR NeighborNum;
	MT7610_BTM_NEIGHBOR Neighbor[MT7610_BTM_MAX_NEIGHBORS];
} MT7610_BTM_BSS;

/* Per station; MacTableInsertEntry zeroes it for every new association. */
typedef struct _MT7610_BTM_STA {
	BOOLEAN Capable;		/* Extended Capabilities bit 19 in (Re)Assoc Request */
	UCHAR RequestToken;		/* last BTM Request sent by this AP */
	UCHAR LastToken;
	UCHAR LastStatus;
	BOOLEAN HasTarget;
	UCHAR LastTarget[MAC_ADDR_LEN];
	ULONG QueryCount;
	ULONG RequestCount;
	ULONG ResponseCount;
} MT7610_BTM_STA;

struct _RTMP_ADAPTER;
struct _MAC_TABLE_ENTRY;
struct _MLME_QUEUE_ELEM;
struct _EXT_CAP_INFO_ELEMENT;

VOID Mt7610BtmReadProfile(struct _RTMP_ADAPTER *pAd, PSTRING tmpbuf, PSTRING buffer);
VOID Mt7610BtmExtCap(struct _RTMP_ADAPTER *pAd, UCHAR apidx, struct _EXT_CAP_INFO_ELEMENT *pExtCap);
VOID Mt7610BtmUpdateStation(struct _RTMP_ADAPTER *pAd, struct _MAC_TABLE_ENTRY *pEntry,
			    const UCHAR *pExtCap, UCHAR ExtCapLen);
VOID Mt7610PeerWnmAction(struct _RTMP_ADAPTER *pAd, struct _MLME_QUEUE_ELEM *Elem);
INT Set_Mt7610BtmReq_Proc(struct _RTMP_ADAPTER *pAd, PSTRING arg);
INT Set_Mt7610BtmNeighbor_Proc(struct _RTMP_ADAPTER *pAd, PSTRING arg);
INT Show_Mt7610Btm_Proc(struct _RTMP_ADAPTER *pAd, PSTRING arg);

#endif /* MT7610_BTM_H */
