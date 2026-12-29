# ASUS RT-N56U A1 port

Owner request: [issue #113](https://github.com/Andrzej1973/padavan-classic-builder/issues/113).
The hardware study and the size estimates are in the
[assessment](RT-N56U-A1-ASSESSMENT.md). The port replays the WR1200JS recipe and
exchanges the hardware and the services that do not fit in 8 MiB of flash.
There is one profile, Standard.

## Hardware

| Part | Source in this port |
| --- | --- |
| RT3883, one core, 128 MB RAM, Linux 4.4.302 | [kernel options](../tools/rt3883/kernel.py) |
| 8 MiB parallel NOR flash, firmware at `0x50000`, limit `0x790000` (7,929,856 bytes) | [device tree](../tools/rt3883/dts), from the Padavan 3.4 profile |
| Ethernet: one gigabit port, WAN and LAN as VLANs | LEDE 17.01 frame engine driver |
| RTL8367M switch: WAN on port 4, LAN1 to LAN4 on 3, 2, 1, 0 | Padavan 3.4 driver, [switch.py](../tools/rt3883/switch.py) |
| 5 GHz: RT3883 | `rt2860v2` in the kernel, with the Linux 4.4 port of the Mi Mini |
| 2.4 GHz: RT3092 on PCIe | `rt3090_ap.ko` |
| USB 2.0, two ports, no power switch | Linux EHCI and OHCI drivers |
| Reset, WPS, four LEDs | [device tree](../tools/rt3883/dts) |

Band Steering uses the WR1200JS service. Both radio drivers got the steering code
of the MT7612E driver, as on the Mi Mini.

## Services

The compact Standard candidate adds Zapret2 and disables SFE. It keeps
HTTP WebUI and Dropbear SSH and builds with size optimization. OpenSSL,
HTTPS WebUI and curl/QUIC are excluded. The earlier full configuration
produced a TRX exceeding the 7,929,856-byte partition limit in
[run 52485230819](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52485230819).
Both compact builds below passed the image and packaging checks in CI.

Kept: Classic WebUI in English, Ukrainian and Russian, guest networks, Band
Steering, Privoxy, USB modems, WireGuard and AmneziaWG, the IPSet tool and kernel
modules, USB drives with FAT, exFAT and ext4 (no file sharing services) and RAW
printing (TCP port 9100).

| Left out | Reason |
| --- | --- |
| CAKE/SQM, Shadowsocks, ZeroTier | owner's decision |
| OpenSSL, HTTPS WebUI, curl/QUIC, Stubby, DoH, DDNS over HTTPS, WPA-Enterprise client | flash budget |
| IPSet list updates | the page downloads its lists with curl |
| NTFS-3G, disk check and format tools, tcpdump, socat, iperf3, vlmcsd, USB/IP, LPR, u2ec | flash size, variant B |
| IoT profile | needs the MT7603E radio |
| 802.11k/v/r, signal thresholds for weak clients | neither radio driver has them |
| Hardware NAT, hardware IGMP snooping | no driver for this switch and SoC on Linux 4.4 |

The pages, menus and HTTP settings of these services are not in the image;
[image.sh](../tools/rt3883/image.sh) checks it.

## Builds

The workflow [Recipient board firmware](../.github/workflows/mt7621-recipient-firmware.yml)
builds the image with the shared `ccache`, checks the configuration, ROMFS and
size, and keeps the reports. For a ZIP, run
[Padavan Classic Builder](../builder/README.md) with the model `rt-n56u`; the
board is also part of the
[router firmware bundle](../.github/workflows/router-firmware-bundle.yml).

| Run | Revision | Image, bytes | Free of 7,929,856 | SHA-256 |
| --- | --- | ---: | ---: | --- |
| [52164896204](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52164896204), 27 December 2026 | `35a6c8d33052b716442e19edc63734965ad864d2` | 7,219,093 | 710,763 | `4936f4559086f1f6b5f8d4ce905f730f64ae29d34b5f66ccab10ef4f81a0a2e2` |
| [52488496246, size](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52488496246) | `797f333741dd878e3523632a29fe22be19ee0f5b` | 7,215,580 | 714,276 | `14309aa6ccac15603fabc4b12adc15e3607e183346bb55718e87c768f05d42a4` |
| [52488762229, performance](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52488762229) | `581e77480498b3e47339820da2475fd2cdf5e3cd` | 7,736,788 | 193,068 | `c5fe29cf7ce5fa104368bf17b7c6f5ae5d9f755b4ef24c183ad24e9edafddeb2` |

The size build leaves 521,208 more bytes available in the firmware partition.
Both compact builds use the same service selectors and remain hardware-untested.

The downloaded Standard Builder ZIP from the size run passed all 12 payload
checksums. Its manifest revision, TRX size and TRX hash match the CI report.
Its effective configuration includes Zapret2 and excludes HTTPS WebUI,
SFE and curl/QUIC. ZIP SHA-256:
`3e50b3c080bec05ed301fcc32fd1a94ada4fb9dfaecc6a10092bc9007e989b31`.

The downloaded performance ZIP also passed all 12 payload checksums.
Its effective service selectors, TRX size and TRX hash matched the profile
and CI evidence above. ZIP SHA-256:
`201ed7fe553fe0136c417b587a82d5db8b8840980a6f0f60cb6d4b792e670b9d`.

Checked in this image: header and payload checksums, size limit, all files
against the build tree, 159 kernel modules against Linux 4.4.302, versions of
the shared services, WebUI routes and dictionaries, Band Steering in both radio
drivers, the service and the WebUI, and the absence of the services left out.

Not checked:

- Nothing has run on a router: start, acceptance by the ASUS loader, both
  radios, Band Steering with real clients, the switch, USB and modems, LEDs and
  buttons.
- The look of the pages in a wide and a narrow browser window.
- The console speed. The port uses 115200 from the Padavan 3.4 profile; LEDE
  17.01 used 57600.

## Using the Classic profiles

**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

This image targets the ASUS RT-N56U with hardware revision **A1** only. The
revision is printed on the label. Revision B1 has another processor: do not
install the image on it. Have a recovery method that works without the installed
firmware, such as the ASUS rescue mode or a UART console. Before installing, save
the settings and copy the **Factory** partition, which holds the radio
calibration; `cat /proc/mtd` lists the partition numbers, for example
`dd if=/dev/mtdN of=/tmp/factory.bin`.

- Standard provides the main and guest Wi-Fi networks. Change the default
  passwords after the first start.
- The WebUI works over HTTP only. Do not open it to the Internet; use WireGuard
  for remote access.
- DDNS updates work only with providers that accept plain HTTP. The account name
  and password then travel without encryption.
