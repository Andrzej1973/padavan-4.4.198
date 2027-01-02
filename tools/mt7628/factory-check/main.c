/* Start the calibration code of the driver with a good and with three bad Factory partitions. */
#include "rt_config.h"

NDIS_STATUS rtmp_nv_init(RTMP_ADAPTER *);
VOID rtmp_ee_flash_write_all(PRTMP_ADAPTER, USHORT *);
int Set_EECMD_Proc(PRTMP_ADAPTER, PUCHAR);

enum { VALID, BLANK, WRONG_CHIP, UNREADABLE, CASES };
static const char *const names[CASES] = {"valid", "blank", "wrong chip", "unreadable"};
static UCHAR factory[0x10000];
static int writes, unreadable;

int mt_mtd_read_nm_wifi(char *name, loff_t from, size_t length, u_char *buffer)
{
	if (unreadable || strcmp(name, "Factory"))
		return -5;
	memcpy(buffer, factory + from, length);
	return 0;
}

void RtmpFlashRead(UCHAR *p, ULONG a, ULONG b)
{
	mt_mtd_read_nm_wifi("Factory", a, b, p);
}

void RtmpFlashWrite(UCHAR *p, ULONG a, ULONG b)
{
	writes++;
	memcpy(factory + a, p, b);
}

int main(void)
{
	static UCHAR builtin[1024], before[sizeof(factory)];
	int kind, failed = 0;
	size_t i;

	memset(builtin, 0xd0, sizeof(builtin));
	builtin[0] = 0x28;
	builtin[1] = 0x76;
	for (kind = 0; kind < CASES; kind++) {
		RTMP_ADAPTER adapter = {0};
		UCHAR reset[] = "1";
		int started, own, good;

		adapter.chipCap.EEPROM_DEFAULT_BIN = builtin;
		adapter.chipCap.EEPROM_DEFAULT_BIN_SIZE = sizeof(builtin);
		adapter.infType = RTMP_DEV_INF_RBUS;
		for (i = 0; i < sizeof(factory); i++)
			factory[i] = kind == BLANK ? 0xff : i * 7 + 3;
		if (kind != BLANK) {
			factory[0] = 0x28;
			factory[1] = kind == WRONG_CHIP ? 0x15 : 0x76;
		}
		memcpy(before, factory, sizeof(factory));
		writes = 0;
		unreadable = kind == UNREADABLE;
		started = rtmp_nv_init(&adapter) == NDIS_STATUS_SUCCESS;
		own = !memcmp(adapter.EEPROMImage, before, EEPROM_SIZE);
		good = started == (kind == VALID) && (kind != VALID || own) &&
			memcmp(adapter.EEPROMImage + 16, builtin + 16, EEPROM_SIZE - 16);
		/* What private commands can do while the radio runs. */
		rtmp_ee_flash_write(&adapter, 0x20, 0x1234);
		rtmp_ee_flash_write_all(&adapter, (USHORT *)builtin);
		if (kind == VALID)
			Set_EECMD_Proc(&adapter, reset);
		good = good && !writes && !memcmp(before, factory, sizeof(factory));
		printf("%s Factory %s: radio %s, %d flash writes\n", good ? "PASS" : "FAIL", names[kind],
		       started ? "starts" : "stays off", writes);
		failed |= !good;
	}
	return failed;
}
