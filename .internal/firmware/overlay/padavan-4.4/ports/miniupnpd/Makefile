SRC_VER = 2.3.14
SRC_NAME = miniupnpd-$(SRC_VER)
SRC_URL = https://github.com/miniupnp/miniupnp/releases/download/miniupnpd_2_3_14/$(SRC_NAME).tar.gz

THISDIR = $(shell pwd)
IPTABLESPATH = $(ROOTDIR)/user/iptables/iptables-1.8.7

all: download_test extract_test config_test
	$(MAKE) -j$(HOST_NCPU) -C $(SRC_NAME) miniupnpd

download_test:
	( if [ ! -f $(SRC_NAME).tar.gz ]; then \
		wget -t5 --timeout=20 -O $(SRC_NAME).tar.gz $(SRC_URL); \
	fi )

extract_test:
	( if [ ! -d $(SRC_NAME) ]; then \
		tar xzf $(SRC_NAME).tar.gz && \
		patch -d $(SRC_NAME) -p1 -i $(THISDIR)/padavan.patch; \
	fi )

# pkg-config would describe the build host. IPv6 stays disabled: it needs IGDv2.
config_test:
	( if [ ! -f $(SRC_NAME)/config.h ]; then \
		cd $(SRC_NAME) && PKG_CONFIG=false ./configure \
			--firewall=iptables \
			--iptablespath=$(IPTABLESPATH) \
			--host-os=Linux \
			--host-os-version=4.4.198 \
			--host-machine=mips \
			--vendorcfg \
			--leasefile \
			--disable-pppconn \
			--disable-tests; \
	fi )

clean:
	if [ -f $(SRC_NAME)/config.mk ]; then $(MAKE) -C $(SRC_NAME) clean; fi

romfs:
	$(ROMFSINST) $(SRC_NAME)/miniupnpd /usr/bin/miniupnpd
