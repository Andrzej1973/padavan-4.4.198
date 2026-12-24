/* SPDX-License-Identifier: GPL-2.0-only */
/*
 * IEEE 802.11v BSS Transition Management (BTM) frame helpers for the
 * MT7610E AP driver used by the SNR-CPE-ME1 port.
 *
 * This is an original implementation written from IEEE Std 802.11-2016:
 *   9.4.2.26  Extended Capabilities element (bit 19, BSS Transition)
 *   9.4.2.37  Neighbor Report element and its subelement 3
 *             (BSS Transition Candidate Preference)
 *   9.6.14.8  BSS Transition Management Query frame
 *   9.6.14.9  BSS Transition Management Request frame
 *   9.6.14.10 BSS Transition Management Response frame
 *   Annex E   global operating classes (20 MHz rows)
 * It contains no vendor code and has no driver dependencies, so the host
 * unit test (test_mt7610_btm_frame.c) compiles exactly this file.
 */
#ifndef MT7610_BTM_FRAME_H
#define MT7610_BTM_FRAME_H

#ifdef __KERNEL__
#include <linux/types.h>
#else
#include <stddef.h>
#include <stdint.h>
typedef uint8_t u8;
typedef uint32_t u32;
#endif

#define MT7610_BTM_CATEGORY_WNM		10
#define MT7610_BTM_ACTION_QUERY		6
#define MT7610_BTM_ACTION_REQUEST	7
#define MT7610_BTM_ACTION_RESPONSE	8

/* Request Mode field bits (9.6.14.9). */
#define MT7610_BTM_MODE_PREF_LIST	0x01
#define MT7610_BTM_MODE_ABRIDGED	0x02

#define MT7610_BTM_EID_NEIGHBOR_REPORT	52
#define MT7610_BTM_SUBEID_CANDIDATE_PREF 3
/* BSSID(6) + BSSID Information(4) + Operating Class + Channel + PHY Type. */
#define MT7610_BTM_NEIGHBOR_FIXED_LEN	13
/* Element header, fixed fields and one 3-octet preference subelement. */
#define MT7610_BTM_NEIGHBOR_ELEMENT_LEN	(2 + MT7610_BTM_NEIGHBOR_FIXED_LEN + 3)
/* Category, Action, Dialog Token, Request Mode, Disassociation Timer(2), Validity. */
#define MT7610_BTM_REQUEST_FIXED_LEN	7
#define MT7610_BTM_MAX_CANDIDATES	8

/* Extended Capabilities bit 19: octet 2, bit 3. */
#define MT7610_BTM_EXT_CAP_OCTET	2
#define MT7610_BTM_EXT_CAP_MASK		0x08

/* dot11PHYType values (Annex C). */
#define MT7610_BTM_PHY_HT		7
#define MT7610_BTM_PHY_VHT		9

#define MT7610_BTM_STATUS_ACCEPT	0

struct mt7610_btm_candidate {
	u8 bssid[6];
	u8 op_class;
	u8 channel;
	u8 phy_type;
	u8 preference;		/* 1..255; 255 is the most preferred */
};

/* Parsed BTM Query or Response frame body. */
struct mt7610_btm_rx {
	u8 action;
	u8 token;
	u8 reason;		/* Query: BSS Transition Query Reason */
	u8 status;		/* Response: Status Code */
	u8 termination_delay;	/* Response: BSS Termination Delay */
	u8 has_target;		/* Response: Target BSSID present (status 0) */
	u8 target[6];
	u8 candidates;		/* Neighbor Report elements in the candidate list */
};

/* Parsed "iwpriv ... set BtmReq=" and "BtmNeighbor=" arguments. */
struct mt7610_btm_command {
	u8 station[6];		/* BtmReq only */
	u8 has_target;
	struct mt7610_btm_candidate target;
};

/* Global operating class for a 20 MHz channel, or 0 when the channel is invalid. */
u8 mt7610_btm_op_class(unsigned int channel);
u8 mt7610_btm_phy_type(unsigned int channel);
/* Fill op_class and phy_type from channel. Returns 0, or -1 for an invalid channel. */
int mt7610_btm_candidate_init(struct mt7610_btm_candidate *candidate, const u8 *bssid,
			      unsigned int channel, unsigned int preference);

/*
 * Build a BTM Request body starting at the Category field.  The Preferred
 * Candidate List Included bit follows the candidate count; Abridged is only
 * kept when candidates are present.  Returns the body length, or 0 when the
 * arguments are invalid or the body does not fit in room.
 */
size_t mt7610_btm_build_request(u8 *out, size_t room, u8 token, u8 mode, u8 validity,
				const struct mt7610_btm_candidate *candidates, unsigned int count);

/*
 * Parse a frame body starting at the Category field.  Returns 0 for a
 * well-formed BTM Query or Response, -2 for other WNM actions and -1 for a
 * malformed or foreign frame.  Every read is bounded by len.
 */
int mt7610_btm_parse(const u8 *body, size_t len, struct mt7610_btm_rx *rx);

/* Whether an Extended Capabilities element body advertises BSS Transition. */
int mt7610_btm_ext_cap_has_btm(const u8 *ext_cap, size_t len);

const char *mt7610_btm_status_text(u8 status);

/* "aa:bb:cc:dd:ee:ff" only. Returns 0 on success. */
int mt7610_btm_parse_mac(const char *text, size_t len, u8 *mac);
/*
 * BtmReq:      "<sta>" or "<sta>-<bssid>-<channel>[-<preference>]"
 * BtmNeighbor: "<bssid>-<channel>[-<preference>]"  (with_station = 0)
 * Returns 0 on success.
 */
int mt7610_btm_parse_command(const char *arg, int with_station, struct mt7610_btm_command *command);

#endif /* MT7610_BTM_FRAME_H */
