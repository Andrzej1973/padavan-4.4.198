/* Just enough of the driver environment to run its ee_flash.c on the host. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <sys/types.h>
typedef uint16_t USHORT, UINT16;
typedef uint32_t UINT32, UINT;
typedef unsigned char UCHAR, *PUCHAR, BOOLEAN, u_char;
typedef int INT, NDIS_STATUS, RTMP_OS_FS_INFO;
typedef unsigned long ULONG;
typedef char RTMP_STRING;
typedef FILE *RTMP_OS_FD;
#define VOID void
#define IN
#define TRUE 1
#define FALSE 0
#define NDIS_STATUS_SUCCESS 0
#define NDIS_STATUS_FAILURE 1
#define EEPROM_SIZE 0x400
#define MAX_EEPROM_BUFFER_SIZE 1024
#define EEPROM_DEFAULT_FILE_PATH "/nonexistent"
#define RTMP_DEV_INF_RBUS 5
#define MTWF_LOG(a, b, c, d) do { } while (0)
#define le2cpu16(x) (x)
#define NdisMoveMemory memcpy
#define NdisZeroMemory(p, n) memset(p, 0, n)
#define RtmpOSFSInfoChange(a, b) do { *(a) = 0; } while (0)
#define RtmpOSFileOpen(a, b, c) NULL
#define IS_FILE_OPEN_ERR(f) ((f) == NULL)
#define RtmpOSFileRead(f, p, n) 0
#define RtmpOSFileClose(f) 0
#define simple_strtol strtol
#define RT28xx_EEPROM_READ16(a, o, v) rtmp_ee_flash_read(a, o, &(v))
#define RT28xx_EEPROM_WRITE16(a, o, v) rtmp_ee_flash_write(a, o, v)
#define RandomByte(a) 0x5a
typedef struct {
	struct {
		int ee_inited;
		UCHAR *EEPROM_DEFAULT_BIN;
		int EEPROM_DEFAULT_BIN_SIZE;
	} chipCap;
	UCHAR *eebuf, EEPROMImage[1024];
	UINT32 flash_offset;
	int infType;
} RTMP_ADAPTER, *PRTMP_ADAPTER;
void RtmpFlashRead(UCHAR *p, ULONG a, ULONG b);
void RtmpFlashWrite(UCHAR *p, ULONG a, ULONG b);
int rtmp_ee_flash_write(PRTMP_ADAPTER, USHORT, USHORT);
BOOLEAN rtmp_ee_flash_read(PRTMP_ADAPTER, UINT16, UINT16 *);
