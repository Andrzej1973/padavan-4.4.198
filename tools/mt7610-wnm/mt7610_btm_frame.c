/* SPDX-License-Identifier: GPL-2.0-only */
/*
 * IEEE 802.11v BSS Transition Management frame helpers for MT7610E.
 * See mt7610_btm_frame.h for the specification clauses this follows.
 */
#ifdef __KERNEL__
#include <linux/string.h>
#else
#include <string.h>
#endif

#include "mt7610_btm_frame.h"

/* BSSID Information: AP Reachability = 3 ("reachable"), nothing else asserted. */
#define MT7610_BTM_BSSID_INFO_REACHABLE	0x00000003u

u8 mt7610_btm_op_class(unsigned int channel)
{
	if (channel >= 1 && channel <= 13)
		return 81;
	if (channel == 14)
		return 82;
	/* Upper 5 GHz band: 149-161 in class 124, 165-177 in class 125. */
	if (channel % 4 == 1 && channel >= 149 && channel <= 177)
		return channel <= 161 ? 124 : 125;
	if (channel % 4)
		return 0;
	if (channel >= 36 && channel <= 48)
		return 115;
	if (channel >= 52 && channel <= 64)
		return 118;
	if (channel >= 100 && channel <= 144)
		return 121;
	return 0;
}

u8 mt7610_btm_phy_type(unsigned int channel)
{
	return channel > 14 ? MT7610_BTM_PHY_VHT : MT7610_BTM_PHY_HT;
}

int mt7610_btm_candidate_init(struct mt7610_btm_candidate *candidate, const u8 *bssid,
			      unsigned int channel, unsigned int preference)
{
	u8 op_class = mt7610_btm_op_class(channel);

	if (!op_class || preference < 1 || preference > 255)
		return -1;
	memcpy(candidate->bssid, bssid, 6);
	candidate->op_class = op_class;
	candidate->channel = (u8)channel;
	candidate->phy_type = mt7610_btm_phy_type(channel);
	candidate->preference = (u8)preference;
	return 0;
}

size_t mt7610_btm_build_request(u8 *out, size_t room, u8 token, u8 mode, u8 validity,
				const struct mt7610_btm_candidate *candidates, unsigned int count)
{
	size_t length = MT7610_BTM_REQUEST_FIXED_LEN;
	unsigned int index;
	u8 *cursor;

	/* A Validity Interval of 0 is reserved. */
	if (!validity || count > MT7610_BTM_MAX_CANDIDATES || (count && !candidates))
		return 0;
	length += (size_t)count * MT7610_BTM_NEIGHBOR_ELEMENT_LEN;
	if (length > room)
		return 0;

	mode &= MT7610_BTM_MODE_PREF_LIST | MT7610_BTM_MODE_ABRIDGED;
	if (count)
		mode |= MT7610_BTM_MODE_PREF_LIST;
	else
		mode = 0;

	out[0] = MT7610_BTM_CATEGORY_WNM;
	out[1] = MT7610_BTM_ACTION_REQUEST;
	out[2] = token;
	out[3] = mode;
	out[4] = 0;	/* Disassociation Timer (little endian): no disassociation */
	out[5] = 0;
	out[6] = validity;
	cursor = out + MT7610_BTM_REQUEST_FIXED_LEN;

	for (index = 0; index < count; index++) {
		const struct mt7610_btm_candidate *candidate = &candidates[index];
		u32 info = MT7610_BTM_BSSID_INFO_REACHABLE;

		*cursor++ = MT7610_BTM_EID_NEIGHBOR_REPORT;
		*cursor++ = MT7610_BTM_NEIGHBOR_ELEMENT_LEN - 2;
		memcpy(cursor, candidate->bssid, 6);
		cursor += 6;
		*cursor++ = (u8)info;
		*cursor++ = (u8)(info >> 8);
		*cursor++ = (u8)(info >> 16);
		*cursor++ = (u8)(info >> 24);
		*cursor++ = candidate->op_class;
		*cursor++ = candidate->channel;
		*cursor++ = candidate->phy_type;
		*cursor++ = MT7610_BTM_SUBEID_CANDIDATE_PREF;
		*cursor++ = 1;
		*cursor++ = candidate->preference;
	}
	return length;
}

int mt7610_btm_parse(const u8 *body, size_t len, struct mt7610_btm_rx *rx)
{
	size_t pos;

	memset(rx, 0, sizeof(*rx));
	/* The category must be exact: 0x8a is an error return of category 10. */
	if (!body || len < 3 || body[0] != MT7610_BTM_CATEGORY_WNM)
		return -1;
	rx->action = body[1];
	rx->token = body[2];

	switch (rx->action) {
	case MT7610_BTM_ACTION_QUERY:
		if (len < 4)
			return -1;
		rx->reason = body[3];
		pos = 4;
		break;
	case MT7610_BTM_ACTION_RESPONSE:
		if (len < 5)
			return -1;
		rx->status = body[3];
		rx->termination_delay = body[4];
		pos = 5;
		if (rx->status == MT7610_BTM_STATUS_ACCEPT) {
			if (len - pos < 6)
				return -1;
			memcpy(rx->target, body + pos, 6);
			rx->has_target = 1;
			pos += 6;
		}
		break;
	default:
		return -2;
	}

	/* Optional BSS Transition Candidate List: a sequence of elements. */
	while (pos < len) {
		size_t element_len;

		if (len - pos < 2)
			return -1;
		element_len = body[pos + 1];
		if (len - pos - 2 < element_len)
			return -1;
		if (body[pos] == MT7610_BTM_EID_NEIGHBOR_REPORT &&
		    element_len >= MT7610_BTM_NEIGHBOR_FIXED_LEN && rx->candidates < 255)
			rx->candidates++;
		pos += 2 + element_len;
	}
	return 0;
}

int mt7610_btm_ext_cap_has_btm(const u8 *ext_cap, size_t len)
{
	return ext_cap && len > MT7610_BTM_EXT_CAP_OCTET &&
	       (ext_cap[MT7610_BTM_EXT_CAP_OCTET] & MT7610_BTM_EXT_CAP_MASK);
}

const char *mt7610_btm_status_text(u8 status)
{
	static const char *const text[] = {
		"accept",
		"reject: unspecified",
		"reject: insufficient beacon",
		"reject: insufficient capacity",
		"reject: transition undesired",
		"reject: delay requested",
		"reject: candidate list provided",
		"reject: no suitable candidates",
		"reject: leaving ESS",
	};

	return status < sizeof(text) / sizeof(text[0]) ? text[status] : "reserved";
}

static int hex_value(char c)
{
	if (c >= '0' && c <= '9')
		return c - '0';
	if (c >= 'a' && c <= 'f')
		return c - 'a' + 10;
	if (c >= 'A' && c <= 'F')
		return c - 'A' + 10;
	return -1;
}

int mt7610_btm_parse_mac(const char *text, size_t len, u8 *mac)
{
	unsigned int index;

	if (!text || len != 17)
		return -1;
	for (index = 0; index < 6; index++) {
		int high = hex_value(text[index * 3]);
		int low = hex_value(text[index * 3 + 1]);

		if (high < 0 || low < 0 || (index < 5 && text[index * 3 + 2] != ':'))
			return -1;
		mac[index] = (u8)(high << 4 | low);
	}
	return 0;
}

/* Decimal 1..999 without sign, spaces or leading zero. */
static int parse_number(const char *text, size_t len, unsigned int *value)
{
	size_t index;

	if (!len || len > 3 || text[0] == '0')
		return -1;
	*value = 0;
	for (index = 0; index < len; index++) {
		if (text[index] < '0' || text[index] > '9')
			return -1;
		*value = *value * 10 + (unsigned int)(text[index] - '0');
	}
	return 0;
}

int mt7610_btm_parse_command(const char *arg, int with_station, struct mt7610_btm_command *command)
{
	const char *field[5];
	size_t field_len[5];
	unsigned int fields = 0, channel, preference = 255;
	const char *cursor = arg;
	u8 bssid[6];
	unsigned int first;

	memset(command, 0, sizeof(*command));
	if (!arg)
		return -1;
	for (;;) {
		const char *end = cursor;

		while (*end && *end != '-')
			end++;
		if (fields == 5)
			return -1;
		field[fields] = cursor;
		field_len[fields++] = (size_t)(end - cursor);
		if (!*end)
			break;
		cursor = end + 1;
	}

	first = 0;
	if (with_station) {
		if (mt7610_btm_parse_mac(field[0], field_len[0], command->station))
			return -1;
		first = 1;
		if (fields == 1)
			return 0;
	}
	/* bssid, channel and an optional preference. */
	if (fields - first < 2 || fields - first > 3)
		return -1;
	if (mt7610_btm_parse_mac(field[first], field_len[first], bssid) ||
	    parse_number(field[first + 1], field_len[first + 1], &channel))
		return -1;
	if (fields - first == 3 && parse_number(field[first + 2], field_len[first + 2], &preference))
		return -1;
	if (mt7610_btm_candidate_init(&command->target, bssid, channel, preference))
		return -1;
	command->has_target = 1;
	return 0;
}
