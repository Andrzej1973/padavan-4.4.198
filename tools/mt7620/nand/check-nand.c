/* Runs the bad block code of the MT7620 NAND driver on a simulated chip.
 * check-nand.py puts the driver functions in place of DRIVER. The simulation
 * replaces the five functions that talk to the flash controller. */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef long long loff_t_;
#define loff_t loff_t_
typedef uint32_t u32;
#define printk(...) ((void)0)
#define ra_dbg(...) ((void)0)
#define GFP_KERNEL 0
#define GFP_DMA 0
#define kzalloc(size, flags) calloc(1, size)
#define kfree free
#define le32_to_cpu(x) (x)
#define min_t(type, a, b) ((type)(a) < (type)(b) ? (type)(a) : (type)(b))
#define min(a, b) ((a) < (b) ? (a) : (b))
#define BUG() abort()
struct mutex { int locked; };
static void mutex_lock(struct mutex *m) { assert(!m->locked); m->locked = 1; }
static void mutex_unlock(struct mutex *m) { assert(m->locked); m->locked = 0; }
enum { MTD_ERASING = 2, MTD_ERASE_DONE = 8, MTD_ERASE_FAILED = 16 };
enum { MTD_OPS_PLACE_OOB, MTD_OPS_AUTO_OOB, MTD_OPS_RAW };
struct erase_info { uint64_t addr, len, fail_addr; int state; };
struct mtd_oob_ops { unsigned mode; size_t len, retlen, ooblen, oobretlen; uint32_t ooboffs; uint8_t *datbuf, *oobbuf; };
struct nand_oobfree { uint32_t offset, length; };
struct nand_ecclayout { uint32_t eccbytes, eccpos[64], oobavail; struct nand_oobfree oobfree[32]; };
struct mtd_info { uint64_t size; void *priv; };
#define mtd_erase_callback(instr) ((void)(instr))

/* 128 MiB chip: 1024 blocks of 64 pages of 2048 + 64 bytes. */
int is_nand_page_2048 = 1, nand_addrlen = 4;
const unsigned int nand_size_map[2][3] = {{25, 30, 30}, {20, 27, 30}};
HEADER
#define BLOCK_ALIGNED(a) ((a) & (CFG_BLOCKSIZE - 1))
#define SKIP_BAD_BLOCK
#define UBIFS_ECC_0_PATCH
static int ranfc_bbt = 1;
static uint32_t rwfs_offset_begin, rwfs_offset_end;
struct ra_nand_part { int start_blk, end_blk; };
static struct ra_nand_part ra_parts[16];
static int part_num;
static int page_remap(struct ra_nand_chip *ra, int page);
static int write_next_on_fail(struct ra_nand_chip *ra, char *write_buf, int page, int flags, int *to_blk);
static int is_skip_bad_block(struct ra_nand_chip *ra, int page);

enum { BLOCKS = 1024, PAGES = 64, RAW = 2048 + 64 };
static uint8_t *chip;
static int fail_write_page = -1, fail_erase_block = -1;
static uint8_t *raw(int page) { assert(page >= 0 && page < BLOCKS * PAGES); return chip + (size_t)page * RAW; }

static int nfc_select_chip(struct ra_nand_chip *ra, int n) { (void)ra; return n < 1 ? 0 : -1; }
static int nfc_enable_chip(struct ra_nand_chip *ra, unsigned offs, int ro) { (void)ro; return nfc_select_chip(ra, offs >> 27); }
static int nfc_erase_block(struct ra_nand_chip *ra, int page)
{
	(void)ra;
	assert(page % PAGES == 0);
	if (page / PAGES == fail_erase_block)
		return -EIO;
	memset(raw(page), 0xff, PAGES * RAW);
	return 0;
}
int nfc_read_oob(struct ra_nand_chip *ra, int page, unsigned offs, char *buf, int len, int flags)
{
	(void)ra; (void)flags;
	memcpy(buf, raw(page) + 2048 + offs, len);
	return 0;
}
int nfc_write_oob(struct ra_nand_chip *ra, int page, unsigned offs, char *buf, int len, int flags)
{
	(void)ra; (void)flags;
	for (int i = 0; i < len; i++)
		raw(page)[2048 + offs + i] &= buf[i];
	return 0;
}
int nfc_read_page(struct ra_nand_chip *ra, char *buf, int page, int flags)
{
	(void)ra; (void)flags;
	memcpy(buf, raw(page), RAW);
	return 0;
}
int nfc_write_page(struct ra_nand_chip *ra, char *buf, int page, int flags)
{
	(void)flags;
	buf[2048 + ra->badblockpos] = 0xff;
	if (page == fail_write_page) {
		nfc_write_oob(ra, page - page % PAGES, ra->badblockpos, "\x33", 1, 0);
		return -EIO;
	}
	for (int i = 0; i < 2048; i++) {
		assert(raw(page)[i] == 0xff);	/* programmed twice without an erase */
		raw(page)[i] = buf[i];
	}
	/* The controller stores its ECC bytes here. */
	memcpy(raw(page) + 2048 + 6, "\x55\x55\x55", 3);
	return 0;
}

DRIVER

enum { FW = 0x600000 / 0x20000, FW_BLOCKS = 128, CONFIG = FW + FW_BLOCKS, CONFIG_BLOCKS = 4, RWFS = CONFIG + CONFIG_BLOCKS + 4 };
static struct ra_nand_chip ra;
static struct mtd_info mtd = { .size = 1 << 27, .priv = &ra };
static struct nand_ecclayout layout = { .eccbytes = 3, .eccpos = {6, 7, 8}, .oobfree = {{1, 5}, {9, 7}}, .oobavail = 12 };

static void mark(int block) { raw(block * PAGES)[2048] = 0; }
static bool bad(int block) { return raw(block * PAGES)[2048] != 0xff; }
static int erase(int block, int count)
{
	struct erase_info e = { .addr = (uint64_t)block << 17, .len = (uint64_t)count << 17 };
	return ramtd_nand_erase(&mtd, &e);
}
static void flash(int block, const uint8_t *data, size_t len)
{
	size_t done;
	for (size_t i = 0; i < len; i += 2048)
		assert(!ramtd_nand_write(&mtd, ((loff_t)block << 17) + i, 2048, &done, data + i) && done == 2048);
}
static void same(int block, const uint8_t *data, size_t len)
{
	static uint8_t back[5000];
	size_t done;
	for (size_t i = 0; i < len; i += sizeof(back)) {
		size_t n = len - i < sizeof(back) ? len - i : sizeof(back);
		assert(!ramtd_nand_read(&mtd, ((loff_t)block << 17) + i, n, &done, back) && done == n && !memcmp(back, data + i, n));
	}
}
/* The boot loader reads the firmware block by block and steps over bad blocks. */
static void boot_loader_reads(const uint8_t *data, size_t len)
{
	int block = FW;
	for (size_t i = 0; i < len; i += 0x20000, block++) {
		while (bad(block))
			block++;
		for (int page = 0; page < PAGES; page++)
			assert(!memcmp(raw(block * PAGES + page), data + i + page * 2048, 2048));
	}
}

static void start(void)
{
	static char buffers[2][RAW];
	static uint8_t bbt[BLOCKS / 4];
	memset(chip, 0xff, (size_t)BLOCKS * PAGES * RAW);
	memset(bbt, 0, sizeof(bbt));
	fail_write_page = fail_erase_block = -1;
	ra = (struct ra_nand_chip){ .numchips = 1, .chip_shift = 27, .page_shift = 11, .erase_shift = 17, .oob_shift = 6,
		.oob = &layout, .buffers_page = -1, .buffers = buffers[0], .readback_buffers = buffers[1], .bbt = bbt };
	ra.controller = &ra.hwcontrol;
	ra_parts[0] = (struct ra_nand_part){ FW, FW + FW_BLOCKS - 1 };
	ra_parts[1] = (struct ra_nand_part){ CONFIG, CONFIG + CONFIG_BLOCKS - 1 };
	ra_parts[2] = (struct ra_nand_part){ RWFS, BLOCKS - 1 };
	part_num = 3;
	rwfs_offset_begin = RWFS << 17;
	rwfs_offset_end = (1u << 27) - 1;
}

int main(void)
{
	enum { SIZE = 100 * 0x20000 };
	uint8_t *image = malloc(SIZE), settings[0x20000], before[RAW];
	chip = malloc((size_t)BLOCKS * PAGES * RAW);
	srand(1);
	for (int i = 0; i < SIZE; i++)
		image[i] = rand() >> 7;
	memset(settings, 0x42, sizeof(settings));

	for (int round = 0; round < 6; round++) {
		start();
		if (round) {	/* factory bad blocks at the start, side by side and in other partitions */
			mark(FW); mark(FW + 3); mark(FW + 4); mark(FW + 60);
			mark(CONFIG + 1); mark(RWFS + 2);
		}
		nand_do_badscan(&ra);
		assert(!erase(CONFIG, 1));
		flash(CONFIG, settings, sizeof(settings));
		if (round == 2) fail_erase_block = FW + 10;
		if (round == 3) fail_write_page = (FW + 10) * PAGES;
		if (round == 4) fail_write_page = (FW + 20) * PAGES + 63;
		if (round == 5) fail_write_page = (FW + 30) * PAGES + 17;
		assert(!erase(FW, FW_BLOCKS));
		flash(FW, image, SIZE);
		same(FW, image, SIZE);
		same(CONFIG, settings, sizeof(settings));
		boot_loader_reads(image, SIZE);

		/* After a reboot the table comes from the flash again. */
		memset(ra.bbt, 0, BLOCKS / 4);
		nand_do_badscan(&ra);
		same(FW, image, SIZE);
		for (int block = FW; block < RWFS; block++)
			if (block < CONFIG + CONFIG_BLOCKS)
				assert(!ramtd_nand_block_isbad(&mtd, (loff_t)block << 17));
		/* UBI sees the real state and handles it. */
		assert(ramtd_nand_block_isbad(&mtd, (loff_t)(RWFS + 2) << 17) == (round > 0));
		assert(!ramtd_nand_block_isbad(&mtd, (loff_t)(RWFS + 3) << 17));
		assert(!round || erase(RWFS + 2, 1));
		assert(!erase(RWFS + 3, 1));
		memcpy(before, raw((RWFS + 4) * PAGES), RAW);
		assert(!ramtd_nand_block_markbad(&mtd, (loff_t)(RWFS + 3) << 17));
		assert(bad(RWFS + 3) && ramtd_nand_block_isbad(&mtd, (loff_t)(RWFS + 3) << 17));
		assert(!memcmp(before, raw((RWFS + 4) * PAGES), RAW));
		assert(!ra.hwcontrol.locked);
	}
	free(image);
	free(chip);
	puts("PASS MT7620 NAND: bad blocks in firmware, settings and RWFS, failed erase and failed writes");
	return 0;
}
