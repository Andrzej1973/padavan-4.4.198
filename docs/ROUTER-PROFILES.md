# Router profiles

These lists show build selections from the board configurations. The firmware
ZIP includes the effective build configuration for its exact revision.
A selected service can still require activation in Classic WebUI.

## YOUHUA WR1200JS

[Base build configuration](../.internal/firmware/boards/profiles/wr1200js.config) · Linux 4.4.302

### wr1200js-standard

Classic baseline with the board's configured features.

### wr1200js-sqm

Classic with CAKE/SQM included and disabled by default.

### wr1200js-iot

Classic with a separate 2.4 GHz IoT network on ra2.

**Selected services and features**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Shared enabled feature and service selectors**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## Xiaomi Mi WiFi Mini (R1CM)

[Base build configuration](../.internal/firmware/boards/profiles/mi-mini.config) · Linux 4.4.302

### mi-mini-standard

Classic baseline with the board's configured features.

### mi-mini-sqm

Classic with CAKE/SQM included and disabled by default.

**Selected services and features**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Shared enabled feature and service selectors**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LPRD`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## Xiaomi Mi Router 4 (R4)

[Base build configuration](../.internal/firmware/boards/profiles/mi-4.config) · Linux 4.4.302

### mi-4-standard

Classic baseline with the board's configured features.

### mi-4-sqm

Classic with CAKE/SQM included and disabled by default.

### mi-4-iot

Classic with a separate 2.4 GHz IoT network on ra2.

**Selected services and features**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Shared enabled feature and service selectors**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `INCLUDE_AMNEZIAWG`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## ASUS RT-AC1200GU

[Base build configuration](../.internal/firmware/boards/profiles/rt-ac1200gu.config) · Linux 4.4.302

### rt-ac1200gu-standard

Classic baseline with the board's configured features.

### rt-ac1200gu-sqm

Classic with CAKE/SQM included and disabled by default.

### rt-ac1200gu-iot

Classic with a separate 2.4 GHz IoT network on ra2.

**Selected services and features**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Shared enabled feature and service selectors**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SHADOWSOCKS`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## SNR-CPE-ME1

[Base build configuration](../.internal/firmware/boards/profiles/snr-me1.config) · Linux 4.4.302

### snr-me1-standard

Classic baseline with the board's configured features.

### snr-me1-sqm

Classic with CAKE/SQM included and disabled by default.

### snr-me1-iot

Classic with a separate 2.4 GHz IoT network on ra2.

**Selected services and features**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Shared enabled feature and service selectors**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SHADOWSOCKS`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## Xiaomi Mi Router 3G v2

[Base build configuration](../.internal/firmware/boards/profiles/mi-r3gv2.config) · Linux 4.4.302

### mi-r3gv2-standard

Classic baseline with the board's configured features.

### mi-r3gv2-sqm

Classic with CAKE/SQM included and disabled by default.

### mi-r3gv2-iot

Classic with a separate 2.4 GHz IoT network on ra2.

**Selected services and features**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Shared enabled feature and service selectors**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `INCLUDE_AMNEZIAWG`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SHADOWSOCKS`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## Xiaomi Mi Router 3G

[Base build configuration](../.internal/firmware/boards/profiles/mi-r3g.config) · Linux 4.4.302

### mi-r3g-standard

Classic baseline with the board's configured features.

### mi-r3g-sqm

Classic with CAKE/SQM included and disabled by default.

### mi-r3g-iot

Classic with a separate 2.4 GHz IoT network on ra2.

**Selected services and features**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Shared enabled feature and service selectors**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## Lenovo Newifi D1

[Base build configuration](../.internal/firmware/boards/profiles/newifi.config) · Linux 4.4.302

### newifi-standard

Classic baseline with the board's configured features.

### newifi-sqm

Classic with CAKE/SQM included and disabled by default.

### newifi-iot

Classic with a separate 2.4 GHz IoT network on ra2.

**Selected services and features**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Shared enabled feature and service selectors**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## D-Team Newifi D2

[Base build configuration](../.internal/firmware/boards/profiles/newifi3.config) · Linux 4.4.302

### newifi3-standard

Classic baseline with the board's configured features.

### newifi3-sqm

Classic with CAKE/SQM included and disabled by default.

### newifi3-iot

Classic with a separate 2.4 GHz IoT network on ra2.

**Selected services and features**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Shared enabled feature and service selectors**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## TOTOLINK A3004NS

[Base build configuration](../.internal/firmware/boards/profiles/a3004ns.config) · Linux 4.4.302

### a3004ns-standard

Classic baseline with the board's configured features.

### a3004ns-sqm

Classic with CAKE/SQM included and disabled by default.

### a3004ns-iot

Classic with a separate 2.4 GHz IoT network on ra2.

**Selected services and features**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Shared enabled feature and service selectors**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## Lenovo Newifi Mini (Y1)

[Base build configuration](../.internal/firmware/boards/profiles/newifi-mini.config) · Linux 4.4.302

### newifi-mini-standard

Classic baseline with the board's configured features.

### newifi-mini-sqm

Classic with CAKE/SQM included and disabled by default.

**Selected services and features**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Shared enabled feature and service selectors**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LPRD`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## Xiaomi Mi Router 3 (SPI)

[Base build configuration](../.internal/firmware/boards/profiles/mi-3-spi.config) · Linux 4.4.302

### mi-3-spi-standard

Classic baseline with the board's configured features.

### mi-3-spi-sqm

Classic with CAKE/SQM included and disabled by default.

**Selected services and features**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Shared enabled feature and service selectors**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LPRD`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## Xiaomi Mi Router 3

[Base build configuration](../.internal/firmware/boards/profiles/mi-3.config) · Linux 4.4.302

### mi-3-standard

Classic baseline with the board's configured features.

### mi-3-sqm

Classic with CAKE/SQM included and disabled by default.

**Selected services and features**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Shared enabled feature and service selectors**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LPRD`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## ASUS RT-N56U A1

[Base build configuration](../.internal/firmware/boards/profiles/rt-n56u.config) · Linux 4.4.302

### rt-n56u-standard

Classic baseline with the board's configured features.

**Selected services and features**

AmneziaWG, Band Steering, Dropbear SSH, IPSet, Privoxy, USB audio, USB cameras, WireGuard, Zapret2.

**Shared enabled feature and service selectors**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_HID`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_TPROXY`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZRAM`.

## ASUS RT-N56U B1

[Base build configuration](../.internal/firmware/boards/profiles/rt-n56ub1.config) · Linux 4.4.302

### rt-n56ub1-standard

Classic baseline with the board's configured features.

### rt-n56ub1-sqm

Classic with CAKE/SQM included and disabled by default.

### rt-n56ub1-iot

Classic with a separate 2.4 GHz IoT network on ra2.

**Selected services and features**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Shared enabled feature and service selectors**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## Xiaomi Mi Router 4C (R4CM)

[Base build configuration](../.internal/firmware/boards/profiles/mi-4c.config) · Linux 4.4.302

### mi-4c-standard

Classic baseline with the board's configured features.

### mi-4c-sqm

Classic with CAKE/SQM included and disabled by default.

**Selected services and features**

AmneziaWG, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Shared enabled feature and service selectors**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `INCLUDE_AMNEZIAWG`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## TP-Link Archer C20 v4

[Base build configuration](../.internal/firmware/boards/profiles/archer-c20-v4.config) · Linux 4.4.302

### archer-c20-v4-standard

Classic baseline with the board's configured features.

### archer-c20-v4-performance

The services of Standard, compiled for speed instead of size.

**Selected services and features**

Dropbear SSH, IPSet, QUIC, Zapret2, curl.

**Shared enabled feature and service selectors**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_IPV6`, `INCLUDE_CURL`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_QUIC`, `INCLUDE_QUIC_NGTCP2`, `INCLUDE_ZAPRET2`.

## Phicomm K2P (A1/A2)

[Base build configuration](../.internal/firmware/boards/profiles/k2p.config) · Linux 4.4.302

### k2p-standard

Classic baseline with the board's configured features.

### k2p-sqm

Classic with CAKE/SQM included and disabled by default.

**Selected services and features**

AmneziaWG, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Shared enabled feature and service selectors**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `INCLUDE_AMNEZIAWG`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## ASUS RT-N14U

[Base build configuration](../.internal/firmware/boards/profiles/rt-n14u.config) · Linux 4.4.302

### rt-n14u-standard

Classic baseline with the board's configured features.

### rt-n14u-sqm

Classic with CAKE/SQM included and disabled by default.

**Selected services and features**

AmneziaWG, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Shared enabled feature and service selectors**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LPRD`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.
