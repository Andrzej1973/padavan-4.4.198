# Router profiles

These lists show build selections from the board configurations. The firmware
ZIP includes the effective build configuration for its exact revision.
A selected service can still require activation in Classic WebUI.

## YOUHUA WR1200JS

Builder ID: `wr1200js` · Linux 4.4.302

```sh
gh workflow run padavan-classic-builder.yml -f model=wr1200js -f profile=All
```

### wr1200js-standard

Classic baseline with the board's configured features.

[Source build configuration](../.internal/firmware/boards/profiles/wr1200js.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=wr1200js -f profile=Standard
```

### wr1200js-sqm

Classic with CAKE/SQM included and disabled by default.

[Source build configuration](../.internal/firmware/boards/profiles/wr1200js.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=wr1200js -f profile=SQM
```

### wr1200js-iot

Classic with a separate 2.4 GHz IoT network on ra2.

[Source build configuration](../.internal/firmware/boards/profiles/wr1200js.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=wr1200js -f profile=IoT
```

**Selected services and features for Standard, SQM, IoT**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Enabled selectors in the source configuration**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## Xiaomi Mi WiFi Mini (R1CM)

Builder ID: `mi-mini` · Linux 4.4.302

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-mini -f profile=All
```

### mi-mini-standard

Classic baseline with the board's configured features.

[Source build configuration](../.internal/firmware/boards/profiles/mi-mini.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-mini -f profile=Standard
```

### mi-mini-sqm

Classic with CAKE/SQM included and disabled by default.

[Source build configuration](../.internal/firmware/boards/profiles/mi-mini.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-mini -f profile=SQM
```

**Selected services and features for Standard, SQM**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Enabled selectors in the source configuration**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LPRD`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## Xiaomi Mi Router 4 (R4)

Builder ID: `mi-4` · Linux 4.4.302

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-4 -f profile=All
```

### mi-4-standard

Classic baseline with the board's configured features.

[Source build configuration](../.internal/firmware/boards/profiles/mi-4.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-4 -f profile=Standard
```

### mi-4-sqm

Classic with CAKE/SQM included and disabled by default.

[Source build configuration](../.internal/firmware/boards/profiles/mi-4.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-4 -f profile=SQM
```

### mi-4-iot

Classic with a separate 2.4 GHz IoT network on ra2.

[Source build configuration](../.internal/firmware/boards/profiles/mi-4.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-4 -f profile=IoT
```

**Selected services and features for Standard, SQM, IoT**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Enabled selectors in the source configuration**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `INCLUDE_AMNEZIAWG`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## ASUS RT-AC1200GU

Builder ID: `rt-ac1200gu` · Linux 4.4.302

```sh
gh workflow run padavan-classic-builder.yml -f model=rt-ac1200gu -f profile=All
```

### rt-ac1200gu-standard

Classic baseline with the board's configured features.

[Source build configuration](../.internal/firmware/boards/profiles/rt-ac1200gu.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=rt-ac1200gu -f profile=Standard
```

### rt-ac1200gu-sqm

Classic with CAKE/SQM included and disabled by default.

[Source build configuration](../.internal/firmware/boards/profiles/rt-ac1200gu.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=rt-ac1200gu -f profile=SQM
```

### rt-ac1200gu-iot

Classic with a separate 2.4 GHz IoT network on ra2.

[Source build configuration](../.internal/firmware/boards/profiles/rt-ac1200gu.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=rt-ac1200gu -f profile=IoT
```

**Selected services and features for Standard, SQM, IoT**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Enabled selectors in the source configuration**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SHADOWSOCKS`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## SNR-CPE-ME1

Builder ID: `snr-me1` · Linux 4.4.302

```sh
gh workflow run padavan-classic-builder.yml -f model=snr-me1 -f profile=All
```

### snr-me1-standard

Classic baseline with the board's configured features.

[Source build configuration](../.internal/firmware/boards/profiles/snr-me1.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=snr-me1 -f profile=Standard
```

### snr-me1-sqm

Classic with CAKE/SQM included and disabled by default.

[Source build configuration](../.internal/firmware/boards/profiles/snr-me1.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=snr-me1 -f profile=SQM
```

### snr-me1-iot

Classic with a separate 2.4 GHz IoT network on ra2.

[Source build configuration](../.internal/firmware/boards/profiles/snr-me1.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=snr-me1 -f profile=IoT
```

**Selected services and features for Standard, SQM, IoT**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Enabled selectors in the source configuration**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SHADOWSOCKS`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## Xiaomi Mi Router 3G v2

Builder ID: `mi-r3gv2` · Linux 4.4.302

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-r3gv2 -f profile=All
```

### mi-r3gv2-standard

Classic baseline with the board's configured features.

[Source build configuration](../.internal/firmware/boards/profiles/mi-r3gv2.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-r3gv2 -f profile=Standard
```

### mi-r3gv2-sqm

Classic with CAKE/SQM included and disabled by default.

[Source build configuration](../.internal/firmware/boards/profiles/mi-r3gv2.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-r3gv2 -f profile=SQM
```

### mi-r3gv2-iot

Classic with a separate 2.4 GHz IoT network on ra2.

[Source build configuration](../.internal/firmware/boards/profiles/mi-r3gv2.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-r3gv2 -f profile=IoT
```

**Selected services and features for Standard, SQM, IoT**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Enabled selectors in the source configuration**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `INCLUDE_AMNEZIAWG`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SHADOWSOCKS`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## Xiaomi Mi Router 3G

Builder ID: `mi-r3g` · Linux 4.4.302

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-r3g -f profile=All
```

### mi-r3g-standard

Classic baseline with the board's configured features.

[Source build configuration](../.internal/firmware/boards/profiles/mi-r3g.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-r3g -f profile=Standard
```

### mi-r3g-sqm

Classic with CAKE/SQM included and disabled by default.

[Source build configuration](../.internal/firmware/boards/profiles/mi-r3g.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-r3g -f profile=SQM
```

### mi-r3g-iot

Classic with a separate 2.4 GHz IoT network on ra2.

[Source build configuration](../.internal/firmware/boards/profiles/mi-r3g.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-r3g -f profile=IoT
```

**Selected services and features for Standard, SQM, IoT**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Enabled selectors in the source configuration**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## Lenovo Newifi D1

Builder ID: `newifi` · Linux 4.4.302

```sh
gh workflow run padavan-classic-builder.yml -f model=newifi -f profile=All
```

### newifi-standard

Classic baseline with the board's configured features.

[Source build configuration](../.internal/firmware/boards/profiles/newifi.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=newifi -f profile=Standard
```

### newifi-sqm

Classic with CAKE/SQM included and disabled by default.

[Source build configuration](../.internal/firmware/boards/profiles/newifi.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=newifi -f profile=SQM
```

### newifi-iot

Classic with a separate 2.4 GHz IoT network on ra2.

[Source build configuration](../.internal/firmware/boards/profiles/newifi.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=newifi -f profile=IoT
```

**Selected services and features for Standard, SQM, IoT**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Enabled selectors in the source configuration**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## D-Team Newifi D2

Builder ID: `newifi3` · Linux 4.4.302

```sh
gh workflow run padavan-classic-builder.yml -f model=newifi3 -f profile=All
```

### newifi3-standard

Classic baseline with the board's configured features.

[Source build configuration](../.internal/firmware/boards/profiles/newifi3.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=newifi3 -f profile=Standard
```

### newifi3-sqm

Classic with CAKE/SQM included and disabled by default.

[Source build configuration](../.internal/firmware/boards/profiles/newifi3.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=newifi3 -f profile=SQM
```

### newifi3-iot

Classic with a separate 2.4 GHz IoT network on ra2.

[Source build configuration](../.internal/firmware/boards/profiles/newifi3.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=newifi3 -f profile=IoT
```

**Selected services and features for Standard, SQM, IoT**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Enabled selectors in the source configuration**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## TOTOLINK A3004NS

Builder ID: `a3004ns` · Linux 4.4.302

```sh
gh workflow run padavan-classic-builder.yml -f model=a3004ns -f profile=All
```

### a3004ns-standard

Classic baseline with the board's configured features.

[Source build configuration](../.internal/firmware/boards/profiles/a3004ns.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=a3004ns -f profile=Standard
```

### a3004ns-sqm

Classic with CAKE/SQM included and disabled by default.

[Source build configuration](../.internal/firmware/boards/profiles/a3004ns.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=a3004ns -f profile=SQM
```

### a3004ns-iot

Classic with a separate 2.4 GHz IoT network on ra2.

[Source build configuration](../.internal/firmware/boards/profiles/a3004ns.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=a3004ns -f profile=IoT
```

**Selected services and features for Standard, SQM, IoT**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Enabled selectors in the source configuration**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## Lenovo Newifi Mini (Y1)

Builder ID: `newifi-mini` · Linux 4.4.302

```sh
gh workflow run padavan-classic-builder.yml -f model=newifi-mini -f profile=All
```

### newifi-mini-standard

Classic baseline with the board's configured features.

[Source build configuration](../.internal/firmware/boards/profiles/newifi-mini.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=newifi-mini -f profile=Standard
```

### newifi-mini-sqm

Classic with CAKE/SQM included and disabled by default.

[Source build configuration](../.internal/firmware/boards/profiles/newifi-mini.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=newifi-mini -f profile=SQM
```

**Selected services and features for Standard, SQM**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Enabled selectors in the source configuration**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LPRD`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## Xiaomi Mi Router 3 (SPI)

Builder ID: `mi-3-spi` · Linux 4.4.302

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-3-spi -f profile=All
```

### mi-3-spi-standard

Classic baseline with the board's configured features.

[Source build configuration](../.internal/firmware/boards/profiles/mi-3-spi.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-3-spi -f profile=Standard
```

### mi-3-spi-sqm

Classic with CAKE/SQM included and disabled by default.

[Source build configuration](../.internal/firmware/boards/profiles/mi-3-spi.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-3-spi -f profile=SQM
```

**Selected services and features for Standard, SQM**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Enabled selectors in the source configuration**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LPRD`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## Xiaomi Mi Router 3

Builder ID: `mi-3` · Linux 4.4.302

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-3 -f profile=All
```

### mi-3-standard

Classic baseline with the board's configured features.

[Source build configuration](../.internal/firmware/boards/profiles/mi-3.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-3 -f profile=Standard
```

### mi-3-sqm

Classic with CAKE/SQM included and disabled by default.

[Source build configuration](../.internal/firmware/boards/profiles/mi-3.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-3 -f profile=SQM
```

**Selected services and features for Standard, SQM**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Enabled selectors in the source configuration**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LPRD`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## ASUS RT-N56U A1

Builder ID: `rt-n56u` · Linux 4.4.302

```sh
gh workflow run padavan-classic-builder.yml -f model=rt-n56u -f profile=All
```

### rt-n56u-standard

Classic baseline with the board's configured features.

[Source build configuration](../.internal/firmware/boards/profiles/rt-n56u.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=rt-n56u -f profile=Standard
```

**Selected services and features for Standard**

AmneziaWG, Band Steering, Dropbear SSH, IPSet, Privoxy, USB audio, USB cameras, WireGuard, Zapret2.

**Enabled selectors in the source configuration**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_HID`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_TPROXY`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZRAM`.

## ASUS RT-N56U B1

Builder ID: `rt-n56ub1` · Linux 4.4.302

```sh
gh workflow run padavan-classic-builder.yml -f model=rt-n56ub1 -f profile=All
```

### rt-n56ub1-standard

Classic baseline with the board's configured features.

[Source build configuration](../.internal/firmware/boards/profiles/rt-n56ub1.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=rt-n56ub1 -f profile=Standard
```

### rt-n56ub1-sqm

Classic with CAKE/SQM included and disabled by default.

[Source build configuration](../.internal/firmware/boards/profiles/rt-n56ub1.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=rt-n56ub1 -f profile=SQM
```

### rt-n56ub1-iot

Classic with a separate 2.4 GHz IoT network on ra2.

[Source build configuration](../.internal/firmware/boards/profiles/rt-n56ub1.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=rt-n56ub1 -f profile=IoT
```

**Selected services and features for Standard, SQM, IoT**

AmneziaWG, Band Steering, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, USB audio, USB cameras, USB/IP, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Enabled selectors in the source configuration**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `ENABLE_USB`, `INCLUDE_AMNEZIAWG`, `INCLUDE_AUDIO`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_FS_TOOLS`, `INCLUDE_HID`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_NTFS_3G`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_U2EC`, `INCLUDE_USBIP`, `INCLUDE_UVC`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## Xiaomi Mi Router 4C (R4CM)

Builder ID: `mi-4c` · Linux 4.4.302

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-4c -f profile=All
```

### mi-4c-standard

Classic baseline with the board's configured features.

[Source build configuration](../.internal/firmware/boards/profiles/mi-4c.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-4c -f profile=Standard
```

### mi-4c-sqm

Classic with CAKE/SQM included and disabled by default.

[Source build configuration](../.internal/firmware/boards/profiles/mi-4c.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=mi-4c -f profile=SQM
```

**Selected services and features for Standard, SQM**

AmneziaWG, DNS over HTTPS, Dropbear SSH, HTTPS administration, IPSet, Privoxy, QUIC, Shadowsocks SOCKS client, Shadowsocks transparent client, Stubby DNS over TLS, WireGuard, Zapret2, ZeroTier, curl, iperf3.

**Enabled selectors in the source configuration**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_EXFAT`, `ENABLE_EXT4`, `ENABLE_FAT`, `ENABLE_FUSE`, `ENABLE_IPV6`, `ENABLE_SWAP`, `INCLUDE_AMNEZIAWG`, `INCLUDE_CURL`, `INCLUDE_DDNS_SSL`, `INCLUDE_DOH`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_EAP_PEAP`, `INCLUDE_HTTPS`, `INCLUDE_IFB`, `INCLUDE_IMQ`, `INCLUDE_IPERF3`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_NDISC6_RDISC6`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_OPENSSL_EXE`, `INCLUDE_PRIVOXY`, `INCLUDE_QOS`, `INCLUDE_QRENCODE`, `INCLUDE_QUIC`, `INCLUDE_SFE`, `INCLUDE_SOCAT`, `INCLUDE_SSLOCAL`, `INCLUDE_SSREDIR`, `INCLUDE_STUBBY`, `INCLUDE_TCPDUMP`, `INCLUDE_TPROXY`, `INCLUDE_VENDOR_LOGO`, `INCLUDE_VLMCSD`, `INCLUDE_WIREGUARD`, `INCLUDE_WPAD`, `INCLUDE_XFRM`, `INCLUDE_ZAPRET2`, `INCLUDE_ZEROTIER`, `INCLUDE_ZRAM`.

## TP-Link Archer C20 v4

Builder ID: `archer-c20-v4` · Linux 4.4.302

```sh
gh workflow run padavan-classic-builder.yml -f model=archer-c20-v4 -f profile=All
```

### archer-c20-v4-standard

Classic baseline with the board's configured features.

[Source build configuration](../.internal/firmware/boards/profiles/archer-c20-v4.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=archer-c20-v4 -f profile=Standard
```

### archer-c20-v4-performance

The services of Standard, compiled for speed instead of size.

[Source build configuration](../.internal/firmware/boards/profiles/archer-c20-v4-performance.config)

```sh
gh workflow run padavan-classic-builder.yml -f model=archer-c20-v4 -f profile=Performance
```

**Selected services and features for Standard**

Dropbear SSH, IPSet, QUIC, Zapret2, curl.

**Enabled selectors in the source configuration**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_IPV6`, `INCLUDE_CURL`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_WR_BAND_STEERING`, `INCLUDE_ZAPRET2`.

**Selected services and features for Performance**

Band Steering, Dropbear SSH, IPSet, Zapret2, curl.

**Enabled selectors in the source configuration**

`ENABLE_DNSMASQ_REGEX`, `ENABLE_IPV6`, `INCLUDE_CURL`, `INCLUDE_DROPBEAR`, `INCLUDE_DROPBEAR_FAST_CODE`, `INCLUDE_IPSET`, `INCLUDE_LANG_RU`, `INCLUDE_LANG_UK`, `INCLUDE_LUA`, `INCLUDE_OPENSSL_35`, `INCLUDE_OPENSSL_EC`, `INCLUDE_QUIC`, `INCLUDE_QUIC_NGTCP2`, `INCLUDE_ZAPRET2`.
