"""What rc and httpd do differently behind a TP-Link bootloader; prepare-user.py calls prepare().

- The router has one MAC address, in Romfile at 0xf100. The others follow from
  it as in OpenWrt: WAN +1, 5 GHz -1, 2.4 GHz -2, or the address itself for
  the only radio of a board without 5 GHz. The Factory partition holds
  the calibration only and stays read-only, so the Wi-Fi drivers get their
  addresses from the generated profile.
- The web page takes the image of tplink_image.py. It checks the hardware ID,
  the product, the lengths and the MD5, and refuses a TRX or a recovery file.
"""
MAC_SOURCE = '''
/*
 * TP-Link stores one MAC address, in Romfile. The interfaces have the addresses
 * next to it: LAN 0, WAN +1, 5 GHz -1, 2.4 GHz -2. A single radio has the
 * address of the LAN.
 */
int
get_tplink_mac(int shift, unsigned char *ea)
{
	unsigned int tail;

	if (flash_mtd_read("Romfile", 0xf100, ea, ETHER_ADDR_LEN) < 0)
		return -1;
	if ((ea[0] & 0x01) || !(ea[0] | ea[1] | ea[2]))
		return -1;

	tail = ((unsigned int)ea[3] << 16 | (unsigned int)ea[4] << 8 | ea[5]) + shift;
	ea[3] = tail >> 16;
	ea[4] = tail >> 8;
	ea[5] = tail;

	return 0;
}
'''
MAC_TABLE = '''	{
		static const struct { const char *name; int shift; } role[] = {
			{ "il0macaddr", 0 }, { "il1macaddr", 1 }, { "wl_macaddr", -1 }, { "rt_macaddr", @RADIO_2G@ }
		};
		unsigned int i_role;

		/* Without an address the defaults above stay. */
		for (i_role = 0; i_role < sizeof(role) / sizeof(role[0]); i_role++) {
			char *mac = (i_role == 0) ? macaddr_lan : (i_role == 1) ? macaddr_wan :
				    (i_role == 2) ? macaddr_wl : macaddr_rt;

			if (get_tplink_mac(role[i_role].shift, buffer) == 0)
				ether_etoa(buffer, mac);
			nvram_set_temp(role[i_role].name, mac);
		}
	}
'''
WIFI_PROFILE = '''	/* The calibration area has no address for this router. */
	fprintf(fp, "MacAddress=%s\\n", nvram_safe_get(is_aband ? "wl_macaddr" : "rt_macaddr"));

	//CountryRegion
'''
CHECK_HEADER = '''#define TPLINK_HEADER_SIZE	512
#define TPLINK_MD5_OFFSET	0x40

static uint32_t
tplink_number(const void *image, int offset)
{
	const unsigned char *p = (const unsigned char *)image + offset;

	return (uint32_t)p[0] << 24 | (uint32_t)p[1] << 16 | (uint32_t)p[2] << 8 | p[3];
}

/* The length from the header of a TP-Link image, or 0 for an unsuitable one. */
static uint32_t
tplink_image_size(const void *image)
{
	static const unsigned char version[4] = { 3, 0, 0, 0 };
	uint32_t kernel_len = tplink_number(image, 0x78);
	uint32_t rootfs_ofs = tplink_number(image, 0x7c);
	uint32_t rootfs_len = tplink_number(image, 0x80);

	if (memcmp(image, version, sizeof(version)) != 0 ||
	    tplink_number(image, 0x34) != @HW_ID@ ||
	    tplink_number(image, 0x38) != @HW_REV@ ||
	    tplink_number(image, 0x3c) != @HW_VER_ADD@ ||
	    tplink_number(image, 0x74) != TPLINK_HEADER_SIZE ||
	    tplink_number(image, 0x84) != 0 ||
	    tplink_number(image, 0x88) != 0)
		return 0;
	if (kernel_len == 0 || kernel_len > @LIMIT@ || rootfs_len == 0 || rootfs_len > @LIMIT@ ||
	    rootfs_ofs > @LIMIT@ || rootfs_ofs < TPLINK_HEADER_SIZE + kernel_len ||
	    rootfs_ofs + rootfs_len > @LIMIT@)
		return 0;

	return rootfs_ofs + rootfs_len;
}

static int
tplink_md5_valid(const unsigned char *image, size_t size)
{
	static const unsigned char salt[16] = { @SALT@ };
	unsigned char digest[EVP_MAX_MD_SIZE];
	unsigned int digest_len = 0;
	EVP_MD_CTX *ctx = EVP_MD_CTX_new();
	int valid;

	valid = ctx != NULL &&
		EVP_DigestInit_ex(ctx, EVP_md5(), NULL) == 1 &&
		EVP_DigestUpdate(ctx, image, TPLINK_MD5_OFFSET) == 1 &&
		EVP_DigestUpdate(ctx, salt, sizeof(salt)) == 1 &&
		EVP_DigestUpdate(ctx, image + TPLINK_MD5_OFFSET + sizeof(salt),
				 size - TPLINK_MD5_OFFSET - sizeof(salt)) == 1 &&
		EVP_DigestFinal_ex(ctx, digest, &digest_len) == 1 &&
		digest_len == sizeof(salt) &&
		memcmp(digest, image + TPLINK_MD5_OFFSET, sizeof(salt)) == 0;
	EVP_MD_CTX_free(ctx);

	return valid;
}

static int
check_header_image(const char *buf, long *file_len)
{
	int pid_asus_len;
	char pid_asus[16];
	uint32_t size = tplink_image_size(buf);

	if (size == 0) {
		httpd_log("%s: Incorrect %s header!", "Firmware update", "TP-Link image");
		return -1;
	}
'''
CHECK_BODY = '''	if (tplink_image_size(ptr) != (uint32_t)sbuf.st_size) {
		ret = -1;
		httpd_log("%s: Firmware image is corrupted! Please check free space in /tmp!", "Firmware update");
		goto checkcrc_fail;
	}

	if (memcmp(ptr + tplink_number(ptr, 0x7c), "hsqs", 4) != 0 || !tplink_md5_valid(ptr, sbuf.st_size)) {
		ret = -1;
		httpd_log("%s: Firmware image %s has invalid CRC!", "Firmware update", "body");
		goto checkcrc_fail;
	}

'''


def cut(source, start, end, replacement):
    """Replace the text from start up to end; both must occur exactly once."""
    if source.count(start) != 1 or source.count(end, source.index(start)) < 1:
        raise SystemExit(f"Unexpected SDK source at {start[:60]!r}")
    begin = source.index(start)
    return source[:begin] + replacement + source[source.index(end, begin):]


def addresses(user, target, edit):
    shift = 0 if target["radio_5g"] == "none" else -2
    path = user / "rc/ralink.c"
    read = "\tif (flash_mtd_read(MTD_PART_NAME_FACTORY, i_offset, buffer, ETHER_ADDR_LEN) < 0) {\n"
    source = path.read_text(encoding="utf-8")
    if source.count(read) != 2:
        raise SystemExit("Expected the wired and the wireless MAC address commands in ralink.c")
    source = source.replace(read, "\tif (get_tplink_mac(is_wan ? 1 : 0, buffer) < 0) {\n", 1)
    source = source.replace(read, "\tif (get_tplink_mac(is_5ghz ? -1 : " + str(shift) + ", buffer) < 0) {\n", 1)
    path.write_text(source, encoding="utf-8", newline="\n")
    edit(path, ("\ninline int\nget_wired_mac_is_single(void)\n", MAC_SOURCE + "\ninline int\nget_wired_mac_is_single(void)\n"),
         ("\t//CountryRegion\n", WIFI_PROFILE))
    edit(user / "rc/rc.h", ("int get_wired_mac(int is_wan);\n", "int get_wired_mac(int is_wan);\nint get_tplink_mac(int shift, unsigned char *ea);\n"))
    path = user / "rc/common_ex.c"
    source = path.read_text(encoding="utf-8")
    source = cut(source, "#if (BOARD_5G_IN_SOC || !BOARD_HAS_5G_RADIO)\n\ti_offset = OFFSET_MAC_ADDR_WSOC;\n",
                 "#if defined (VENDOR_ASUS)\n\t/* reserved for Ralink.", MAC_TABLE.replace("@RADIO_2G@", str(shift)) + "\n")
    path.write_text(source, encoding="utf-8", newline="\n")
    # The default network names end with the last two bytes of the LAN address.
    edit(user / "rc/rc.c", ("\tunsigned char buffer[2] = {0};\n\tchar lan_mac[]", "\tunsigned char buffer[ETHER_ADDR_LEN] = {0};\n\tchar lan_mac[]"),
         ("\tint i_offset = get_wired_mac_e2p_offset(0) + 4;\n"
          "\tif (flash_mtd_read(MTD_PART_NAME_FACTORY, i_offset, buffer, 2) == 0) {\n"
          '\t\tsprintf(lan_mac, "%02X%02X", buffer[0] & 0xff, buffer[1] & 0xff);\n',
          "\tif (get_tplink_mac(0, buffer) == 0) {\n"
          '\t\tsprintf(lan_mac, "%02X%02X", buffer[4] & 0xff, buffer[5] & 0xff);\n'))


def upload(user, target, edit, salt):
    path = user / "httpd/upload.c"
    header = CHECK_HEADER
    for name, value in {"HW_ID": target["tplink"]["hw_id"], "HW_REV": target["tplink"]["hw_rev"],
                        "HW_VER_ADD": target["tplink"]["hw_ver_add"], "LIMIT": target["firmware_limit"],
                        "SALT": ", ".join(f"0x{byte:02x}" for byte in salt)}.items():
        header = header.replace(f"@{name}@", value)
    source = path.read_text(encoding="utf-8")
    source = cut(source, "static int\ncheck_header_image(", "\n\tpid_asus_len = strlen(BOARD_PID);", header)
    source = cut(source, "\thdr = (image_header_t *)ptr;\n", "checkcrc_fail:\n", CHECK_BODY)
    path.write_text(source, encoding="utf-8", newline="\n")
    edit(path, ("#include <image.h>\n", "#include <openssl/evp.h>\n"),
         ("\t*file_len = (long)(ntohl(hdr->ih_size) + sizeof(image_header_t));\n", "\t*file_len = (long)size;\n"),
         ("\tuint32_t checksum, datalen;\n", ""),
         ("\timage_header_t header2;\n\timage_header_t *hdr, *hdr2=&header2;\n", ""),
         ("(sizeof(image_header_t) + (2 * 1024 * 1024))", "(TPLINK_HEADER_SIZE + (2 * 1024 * 1024))"),
         ('"file", check_header_image, sizeof(image_header_t))', '"file", check_header_image, TPLINK_HEADER_SIZE)'))
    # The MD5 of the header needs OpenSSL also when the web page has no HTTPS.
    https = "LDFLAGS += -L$(STAGEDIR)/lib -lssl -lcrypto\n"
    edit(user / "httpd/Makefile", (https + "endif\n", https + "else\nLDFLAGS += -L$(STAGEDIR)/lib -lcrypto\nendif\n"))


def prepare(user, target, edit, salt):
    addresses(user, target, edit)
    upload(user, target, edit, salt)
