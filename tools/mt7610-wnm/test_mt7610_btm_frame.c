/* SPDX-License-Identifier: GPL-2.0-only */
/* Host test for mt7610_btm_frame.c. Build: cc -Wall -Wextra -Werror -fsanitize=address,undefined */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "mt7610_btm_frame.h"

static int failures;

#define CHECK(cond) do { if (!(cond)) { failures++; fprintf(stderr, "%s:%d: CHECK(%s)\n", __FILE__, __LINE__, #cond); } } while (0)

static const u8 BSSID[6] = {0x02, 0x11, 0x22, 0x33, 0x44, 0x55};

/* Parse from an exact-size heap copy so ASan reports any read past len. */
static int parse_exact(const u8 *bytes, size_t len, struct mt7610_btm_rx *rx)
{
	u8 *copy = malloc(len ? len : 1);
	int result;

	memcpy(copy, bytes, len);
	result = mt7610_btm_parse(copy, len, rx);
	free(copy);
	return result;
}

static void test_op_class(void)
{
	static const unsigned int valid[][2] = {
		{1, 81}, {6, 81}, {13, 81}, {14, 82}, {36, 115}, {48, 115}, {52, 118}, {64, 118},
		{100, 121}, {144, 121}, {149, 124}, {161, 124}, {165, 125}, {177, 125},
	};
	static const unsigned int invalid[] = {0, 15, 32, 35, 37, 68, 96, 148, 150, 181, 200, 255, 1000};
	unsigned int i;

	for (i = 0; i < sizeof(valid) / sizeof(valid[0]); i++)
		CHECK(mt7610_btm_op_class(valid[i][0]) == valid[i][1]);
	for (i = 0; i < sizeof(invalid) / sizeof(invalid[0]); i++)
		CHECK(mt7610_btm_op_class(invalid[i]) == 0);
	CHECK(mt7610_btm_phy_type(6) == MT7610_BTM_PHY_HT);
	CHECK(mt7610_btm_phy_type(36) == MT7610_BTM_PHY_VHT);
}

static void test_build(void)
{
	static const u8 no_list[] = {10, 7, 5, 0, 0, 0, 100};
	static const u8 one[] = {
		10, 7, 9, 0x03, 0, 0, 200,
		52, 16, 0x02, 0x11, 0x22, 0x33, 0x44, 0x55, 0x03, 0, 0, 0, 115, 36, 9, 3, 1, 255,
	};
	struct mt7610_btm_candidate list[MT7610_BTM_MAX_CANDIDATES + 1];
	u8 out[256];
	unsigned int i;

	/* Abridged without a list is cleared; Preferred list bit stays clear. */
	CHECK(mt7610_btm_build_request(out, sizeof(out), 5, MT7610_BTM_MODE_ABRIDGED, 100, NULL, 0) == sizeof(no_list));
	CHECK(!memcmp(out, no_list, sizeof(no_list)));

	CHECK(!mt7610_btm_candidate_init(&list[0], BSSID, 36, 255));
	CHECK(mt7610_btm_build_request(out, sizeof(out), 9, MT7610_BTM_MODE_ABRIDGED, 200, list, 1) == sizeof(one));
	CHECK(!memcmp(out, one, sizeof(one)));
	/* Exact room fits, one octet less does not. */
	CHECK(mt7610_btm_build_request(out, sizeof(one), 9, 0, 200, list, 1) == sizeof(one));
	CHECK(mt7610_btm_build_request(out, sizeof(one) - 1, 9, 0, 200, list, 1) == 0);
	/* Reserved validity, too many candidates and missing list are refused. */
	CHECK(mt7610_btm_build_request(out, sizeof(out), 9, 0, 0, list, 1) == 0);
	for (i = 0; i <= MT7610_BTM_MAX_CANDIDATES; i++)
		CHECK(!mt7610_btm_candidate_init(&list[i], BSSID, 6, 1 + i));
	CHECK(mt7610_btm_build_request(out, sizeof(out), 1, 0, 1, list, MT7610_BTM_MAX_CANDIDATES) ==
	      MT7610_BTM_REQUEST_FIXED_LEN + MT7610_BTM_MAX_CANDIDATES * MT7610_BTM_NEIGHBOR_ELEMENT_LEN);
	CHECK(mt7610_btm_build_request(out, sizeof(out), 1, 0, 1, list, MT7610_BTM_MAX_CANDIDATES + 1) == 0);
	CHECK(mt7610_btm_build_request(out, sizeof(out), 1, 0, 1, NULL, 1) == 0);
	/* Undefined mode bits such as Disassociation Imminent are never sent. */
	CHECK(mt7610_btm_build_request(out, sizeof(out), 1, 0xfc, 1, list, 1) == MT7610_BTM_REQUEST_FIXED_LEN + MT7610_BTM_NEIGHBOR_ELEMENT_LEN);
	CHECK(out[3] == MT7610_BTM_MODE_PREF_LIST);
}

static void test_parse(void)
{
	static const u8 query[] = {10, 6, 9, 0};
	static const u8 query_list[] = {10, 6, 9, 1, 52, 13, 1, 2, 3, 4, 5, 6, 3, 0, 0, 0, 115, 36, 9, 221, 1, 0};
	static const u8 query_truncated[] = {10, 6, 9, 1, 52, 13, 1, 2, 3};
	static const u8 accept[] = {10, 8, 7, 0, 0, 0x02, 0x11, 0x22, 0x33, 0x44, 0x55};
	static const u8 accept_short[] = {10, 8, 7, 0, 0, 0x02, 0x11};
	static const u8 reject[] = {10, 8, 7, 7, 3};
	static const u8 error_return[] = {0x8a, 8, 7, 0, 0, 1, 2, 3, 4, 5, 6};
	static const u8 request[] = {10, 7, 1, 0, 0, 0, 1};
	static const u8 sleep[] = {10, 16, 1, 0};
	struct mt7610_btm_rx rx;

	CHECK(parse_exact(query, sizeof(query), &rx) == 0 && rx.action == 6 && rx.token == 9 && rx.candidates == 0);
	CHECK(parse_exact(query_list, sizeof(query_list), &rx) == 0 && rx.reason == 1 && rx.candidates == 1);
	CHECK(parse_exact(query_truncated, sizeof(query_truncated), &rx) == -1);
	CHECK(parse_exact(query, 3, &rx) == -1);
	CHECK(parse_exact(accept, sizeof(accept), &rx) == 0 && rx.status == 0 && rx.has_target &&
	      !memcmp(rx.target, BSSID, 6));
	CHECK(parse_exact(accept_short, sizeof(accept_short), &rx) == -1);
	CHECK(parse_exact(reject, sizeof(reject), &rx) == 0 && rx.status == 7 && !rx.has_target &&
	      rx.termination_delay == 3);
	CHECK(parse_exact(reject, 4, &rx) == -1);
	CHECK(parse_exact(error_return, sizeof(error_return), &rx) == -1);
	CHECK(parse_exact(request, sizeof(request), &rx) == -2);
	CHECK(parse_exact(sleep, sizeof(sleep), &rx) == -2);
	CHECK(parse_exact(query, 0, &rx) == -1);
	CHECK(mt7610_btm_parse(NULL, 4, &rx) == -1);
}

static void test_fuzz(void)
{
	u8 buffer[64];
	struct mt7610_btm_rx rx;
	unsigned int round;

	srand(1);
	for (round = 0; round < 200000; round++) {
		size_t len = (size_t)(rand() % (int)sizeof(buffer)), i;
		int result;

		for (i = 0; i < len; i++)
			buffer[i] = (u8)rand();
		if (len > 1) {
			buffer[0] = MT7610_BTM_CATEGORY_WNM;
			buffer[1] = (u8)(round & 1 ? MT7610_BTM_ACTION_QUERY : MT7610_BTM_ACTION_RESPONSE);
		}
		result = parse_exact(buffer, len, &rx);
		CHECK(result == 0 || result == -1);
	}
}

static void test_ext_cap(void)
{
	static const u8 btm[] = {0, 0, 0x08, 0};
	static const u8 other[] = {0xff, 0xff, 0xf7, 0xff};

	CHECK(mt7610_btm_ext_cap_has_btm(btm, 3));
	CHECK(!mt7610_btm_ext_cap_has_btm(btm, 2));
	CHECK(!mt7610_btm_ext_cap_has_btm(other, sizeof(other)));
	CHECK(!mt7610_btm_ext_cap_has_btm(NULL, 4));
}

static void test_commands(void)
{
	struct mt7610_btm_command command;
	u8 mac[6];

	CHECK(!mt7610_btm_parse_mac("02:11:22:33:44:55", 17, mac) && !memcmp(mac, BSSID, 6));
	CHECK(!mt7610_btm_parse_mac("02:11:22:33:44:5A", 17, mac) && mac[5] == 0x5a);
	CHECK(mt7610_btm_parse_mac("02-11-22-33-44-55", 17, mac));
	CHECK(mt7610_btm_parse_mac("02:11:22:33:44:5", 16, mac));
	CHECK(mt7610_btm_parse_mac("02:11:22:33:44:5g", 17, mac));

	CHECK(!mt7610_btm_parse_command("aa:bb:cc:dd:ee:ff", 1, &command) && !command.has_target &&
	      command.station[0] == 0xaa);
	CHECK(!mt7610_btm_parse_command("aa:bb:cc:dd:ee:ff-02:11:22:33:44:55-36", 1, &command) &&
	      command.has_target && command.target.op_class == 115 && command.target.phy_type == MT7610_BTM_PHY_VHT &&
	      command.target.preference == 255 && !memcmp(command.target.bssid, BSSID, 6));
	CHECK(!mt7610_btm_parse_command("aa:bb:cc:dd:ee:ff-02:11:22:33:44:55-6-128", 1, &command) &&
	      command.target.op_class == 81 && command.target.phy_type == MT7610_BTM_PHY_HT &&
	      command.target.preference == 128);
	CHECK(mt7610_btm_parse_command("aa:bb:cc:dd:ee:ff-02:11:22:33:44:55", 1, &command));
	CHECK(mt7610_btm_parse_command("aa:bb:cc:dd:ee:ff-02:11:22:33:44:55-37", 1, &command));
	CHECK(mt7610_btm_parse_command("aa:bb:cc:dd:ee:ff-02:11:22:33:44:55-036", 1, &command));
	CHECK(mt7610_btm_parse_command("aa:bb:cc:dd:ee:ff-02:11:22:33:44:55-36-256", 1, &command));
	CHECK(mt7610_btm_parse_command("aa:bb:cc:dd:ee:ff-02:11:22:33:44:55-36-0", 1, &command));
	CHECK(mt7610_btm_parse_command("aa:bb:cc:dd:ee:ff-02:11:22:33:44:55-36-1-1", 1, &command));
	CHECK(mt7610_btm_parse_command("aa:bb:cc:dd:ee:ff-", 1, &command));
	CHECK(mt7610_btm_parse_command("", 1, &command));
	CHECK(!mt7610_btm_parse_command("02:11:22:33:44:55-149-200", 0, &command) &&
	      command.target.op_class == 124 && command.target.preference == 200);
	CHECK(mt7610_btm_parse_command("02:11:22:33:44:55", 0, &command));
	CHECK(mt7610_btm_parse_command(NULL, 0, &command));
}

int main(void)
{
	test_op_class();
	test_build();
	test_parse();
	test_fuzz();
	test_ext_cap();
	test_commands();
	CHECK(!strcmp(mt7610_btm_status_text(0), "accept"));
	CHECK(!strcmp(mt7610_btm_status_text(7), "reject: no suitable candidates"));
	CHECK(!strcmp(mt7610_btm_status_text(9), "reserved"));
	if (failures) {
		printf("FAIL: %d check(s)\n", failures);
		return 1;
	}
	printf("PASS: MT7610E BTM frame helpers\n");
	return 0;
}
