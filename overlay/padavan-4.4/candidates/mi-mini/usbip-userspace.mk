# Use the userspace that matches the pinned Linux 4.4 USBIP sysfs ABI.
SRC_DIR = $(ROOTDIR)/linux-4.4.x/tools/usb/usbip

.PHONY: all configure romfs clean
all: $(SRC_DIR)/Makefile
	$(MAKE) -j$(HOST_NCPU) -C $(SRC_DIR)/libsrc
	# Link the programs directly against the static USB/IP archive, as on
	# WR1200JS (2818c80b). Libtool otherwise embeds the host staging
	# directory as RPATH, which verify-usbip-elf.py rejects.
	$(MAKE) -j$(HOST_NCPU) -C $(SRC_DIR)/src \
		LINK='$$(CCLD) $$(AM_CFLAGS) $$(CFLAGS) $$(AM_LDFLAGS) $$(LDFLAGS) -o $$@' \
		LDADD='../libsrc/.libs/libusbip.a' \
		usbip_DEPENDENCIES='../libsrc/.libs/libusbip.a' \
		usbipd_DEPENDENCIES='../libsrc/.libs/libusbip.a'


$(SRC_DIR)/configure:
	cd $(SRC_DIR) && autoreconf -fi

$(SRC_DIR)/Makefile: $(SRC_DIR)/configure
	cd $(SRC_DIR) && ./configure \
		--prefix=/usr --disable-shared --enable-static \
		--without-tcp-wrappers --with-usbids-dir=/usr/share \
		--host=$(HOST_TARGET) --build=$(HOST_BUILD)

romfs:
	$(ROMFSINST) -p +x $(SRC_DIR)/src/usbip /sbin/usbip
	$(ROMFSINST) -p +x $(SRC_DIR)/src/usbipd /sbin/usbipd

clean:
	if [ -f $(SRC_DIR)/Makefile ]; then $(MAKE) -C $(SRC_DIR) distclean; fi
