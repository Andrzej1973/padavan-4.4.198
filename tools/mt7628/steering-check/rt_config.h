/* What ap_band_steering.c of the MT7628 and MT7610E drivers takes from the driver headers.
 * prepare-steering.py passes BAND_24G and BAND_5G from the real rtmp_def.h. */
#ifndef WR_STEERING_CHECK_RT_CONFIG_H
#define WR_STEERING_CHECK_RT_CONFIG_H
#include <ctype.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef uint8_t UINT8, UCHAR, BOOLEAN, *PUCHAR;
typedef uint16_t USHORT;
typedef uint32_t UINT32;
typedef unsigned long ULONG;
typedef int8_t CHAR, *PCHAR;
typedef int INT, NDIS_SPIN_LOCK, RALINK_TIMER_STRUCT;
typedef void VOID;
typedef char RTMP_STRING, *PSTRING;
#define TRUE 1
#define FALSE 0
#define MAC_ADDR_LEN 6
#define HASH_TABLE_SIZE 256
#define MAIN_MBSSID 0
#define RT_WLAN_EVENT_CUSTOM 1
#define IN
#define PRINT_MAC(a) (a)[0], (a)[1], (a)[2], (a)[3], (a)[4], (a)[5]
#define MAC_ADDR_HASH_INDEX(a) ((UCHAR)((a)[0] ^ (a)[1] ^ (a)[2] ^ (a)[3] ^ (a)[4] ^ (a)[5]))
#define MAC_ADDR_EQUAL(a, b) (!memcmp(a, b, MAC_ADDR_LEN))
#define COPY_MAC_ADDR(to, from) memcpy(to, from, MAC_ADDR_LEN)
#define NdisCopyMemory memcpy
#define NdisZeroMemory(p, n) memset(p, 0, n)
#define OS_NdisAllocateSpinLock(lock) (*(lock) = 1)
#define OS_NdisFreeSpinLock(lock) (*(lock) = 0)
#define NdisAcquireSpinLock(lock) ((*(lock))++)
#define NdisReleaseSpinLock(lock) ((*(lock))--)
#define RTMP_GetCurrentSystemTick(p) (*(p) = 0)
#define ASSERT(x) do { if (!(x)) abort(); } while (0)
#define WMODE_CAP_5G(mode) ((mode) == 5)
#define simple_strtol strtol
#define rstrtok strtok
#define MTWF_LOG(category, sub, level, message) do { } while (0)
#define DBGPRINT(level, message) do { } while (0)
#define copy_from_user(to, from, n) (memcpy(to, from, n), 0)
struct _RTMP_ADAPTER;
typedef struct _RTMP_ADAPTER RTMP_ADAPTER, *PRTMP_ADAPTER;
struct wifi_dev { CHAR func_idx; UCHAR bssid[6]; };
typedef struct { INT ioctl_if; } OS_COOKIE, *POS_COOKIE;
typedef struct { union { struct { void *pointer; USHORT length; } data; } u; } RTMP_IOCTL_INPUT_STRUCT;
struct raw_rssi_info { CHAR raw_rssi[3]; };
typedef struct { INT RssiSample; UCHAR Addr[6]; struct wifi_dev *wdev; } MAC_TABLE_ENTRY, *PMAC_TABLE_ENTRY;
typedef struct { UCHAR Bssid[6]; struct wifi_dev wdev; } MULTISSID_STRUCT;
#define RTMPAvgRssi(pAd, sample) ((CHAR)*(sample))
#ifdef DRIVER_MT7628
#define RSSI_IDX_0 0
#define RSSI_IDX_1 1
#define RSSI_IDX_2 2
#define ConvertToRssi(pAd, info, index) ((info)->raw_rssi[index])
#else
#define RSSI_0 0
#define RSSI_1 1
#define RSSI_2 2
#define ConvertToRssi(pAd, rssi, index) (rssi)
#endif
#include "band_steering_def.h"
struct _RTMP_ADAPTER {
	void *net_dev, *OS_Cookie;
	struct { UCHAR PhyMode, Channel; } CommonCfg;
	struct { UINT32 OneSecFalseCCACnt; } RalinkCounters;
	struct {
		MULTISSID_STRUCT MBSSID[2];
		BOOLEAN BandSteering;
		BND_STRG_CLI_TABLE BndStrgTable;
	} ApCfg;
};
#include "band_steering.h"
void AtoH(RTMP_STRING *source, UCHAR *destination, int length);
MAC_TABLE_ENTRY *MacTableLookup(RTMP_ADAPTER *pAd, UCHAR *address);
INT RtmpOSWrielessEventSend(void *device, UINT32 type, INT flags, PUCHAR source, PUCHAR data, UINT32 length);
#endif
