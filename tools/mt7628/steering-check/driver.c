/* Compile the steering file of one driver as it is, with the call sites of ap.c, ap_auth.c and ap_sync.c. */
#include STEERING_SOURCE
#include "driver.h"

static OS_COOKIE cookie;
static RTMP_ADAPTER adapter;
static MAC_TABLE_ENTRY client;
extern struct driver driver;

void AtoH(RTMP_STRING *source, UCHAR *destination, int length) { (void)source; (void)destination; (void)length; }

MAC_TABLE_ENTRY *MacTableLookup(RTMP_ADAPTER *pAd, UCHAR *address)
{
	return pAd == &adapter && MAC_ADDR_EQUAL(client.Addr, address) ? &client : NULL;
}

INT RtmpOSWrielessEventSend(void *device, UINT32 type, INT flags, PUCHAR source, PUCHAR data, UINT32 length)
{
	if (device != &adapter || type != RT_WLAN_EVENT_CUSTOM || flags != OID_BNDSTRG_MSG)
		abort();
	driver.event(driver.context, data, length);
	return 0;
}

static void up(int steering)
{
	adapter.net_dev = &adapter;
	adapter.OS_Cookie = &cookie;
	adapter.ApCfg.MBSSID[1].wdev.func_idx = 1;
#ifdef DRIVER_MT7628
	adapter.CommonCfg.PhyMode = 2;
	adapter.CommonCfg.Channel = 6;
#else
	adapter.CommonCfg.PhyMode = 5;
	adapter.CommonCfg.Channel = 36;
#endif
	adapter.ApCfg.BandSteering = steering;
	if (adapter.ApCfg.BandSteering)
		BndStrg_Init(&adapter);
}

static void down(void) { BndStrg_Release(&adapter); }

static void request(const uint8_t *message, unsigned length)
{
	RTMP_IOCTL_INPUT_STRUCT input;
	input.u.data.pointer = (void *)message;
	input.u.data.length = length;
	BndStrg_MsgHandle(&adapter, &input);
}

static int frame(RTMP_ADAPTER *pAd, int network, UINT8 type, PUCHAR mac, int8_t rssi)
{
	BOOLEAN pass = TRUE;
#ifdef DRIVER_MT7628
	struct raw_rssi_info info = { { rssi, 0, 0 } };
	struct wifi_dev *wdev = network < 0 ? NULL : &pAd->ApCfg.MBSSID[network].wdev;
	BND_STRG_CHECK_CONNECTION_REQ(pAd, wdev, mac, type, info, FALSE, &pass);
#else
	MULTISSID_STRUCT *bss = network < 0 ? NULL : &pAd->ApCfg.MBSSID[network];
	BOOLEAN *check = network < 0 ? NULL : &pass;
	BND_STRG_CHECK_CONNECTION_REQ(pAd, bss, mac, type, rssi, 0, 0, check);
#endif
	return pass;
}

static int probe(const uint8_t *mac, int8_t rssi) { return frame(&adapter, -1, 0, (PUCHAR)mac, rssi); }

static int authenticate(int network, const uint8_t *mac, int8_t rssi)
{
	return frame(&adapter, network, 3, (PUCHAR)mac, rssi);
}

static void associate(const uint8_t *mac) { COPY_MAC_ADDR(client.Addr, mac); }

static int granted(const uint8_t *mac)
{
	return adapter.ApCfg.BndStrgTable.bInitialized &&
		BndStrg_TableLookup(&adapter.ApCfg.BndStrgTable, (PUCHAR)mac) != NULL;
}

struct driver driver = {
	.up = up, .down = down, .request = request, .probe = probe,
	.authenticate = authenticate, .associate = associate, .granted = granted,
};
