# TP-Link Archer C20 v4 on Padavan Classic

Port of Padavan Classic on Linux 4.4.302 to TP-Link Archer C20 v4: MT7628AN,
MT7610EN, 64 MiB DDR2, 8 MiB SPI NOR, five 100 Mbit/s sockets, no USB.

**NOT TESTED ON HARDWARE.** Archer C20 v4 is admitted to Builder with the
Standard and Performance profiles and the shared recipient recipe. Builder
selection and packaging do not establish device/runtime acceptance. Images target
the stock TP-Link bootloader only; there is no Breed image.

## Which image for which bootloader

| Bootloader | Image | State |
| --- | --- | --- |
| Stock TP-Link U-Boot of v4 | `tp_recovery.bin` for the first installation, `TL_C20-V4-Classic-….bin` for updates from Padavan | built and checked in CI, not tested on a router |
| Stock U-Boot of v5 | none | another flash layout and hardware ID (`0x0c200005`); the v4 images do not fit |

## Hardware revision

The revision is on the label of the router and in the stock web page ("v4").
The stock bootloader checks the hardware ID of an image; v4 has `0x0c200004`.
The facts below agree in OpenWrt and in the Padavan 3.4 profile, unless noted.
No serial log or flash dump of a real router was available.

| Item | Value |
| --- | --- |
| Radios | 2.4 GHz inside the SoC; 5 GHz MT7610EN on PCIe, one stream |
| Switch | WAN on port 0, LAN1 to LAN4 on ports 1 to 4, CPU on 6 |
| Buttons | Reset GPIO 38, WPS GPIO 37, active low |
| LEDs | power 2, LAN 42, WAN green 43, 2.4 GHz 39, 5 GHz 40, active low |
| Not described | WAN orange GPIO 11 and WPS GPIO 41: `rc` has no function for them |

Sources, pinned by revision:

- OpenWrt v24.10.0: [board DTS](https://github.com/openwrt/openwrt/blob/v24.10.0/target/linux/ramips/dts/mt7628an_tplink_archer-c20-v4.dts),
  [flash layout](https://github.com/openwrt/openwrt/blob/v24.10.0/target/linux/ramips/dts/mt7628an_tplink_8m.dtsi),
  [image recipe](https://github.com/openwrt/openwrt/blob/v24.10.0/target/linux/ramips/image/mt76x8.mk);
- OpenWrt commit [5bdd238b](https://github.com/openwrt/openwrt/commit/5bdd238b634a34b038fbea9046893de29a77c000),
  which describes the recovery of the stock bootloader;
- the Padavan 3.4 board profile
  [TPLINK/TL_C20-V4](../.internal/firmware/reference/boards/nilabsent-padavan-ng/trunk/configs/boards/TPLINK/TL_C20-V4)
  of nilabsent/padavan-ng `d2c5846299949c57a4e867284069900b561dd2a4`, used only for hardware facts.

## Stock bootloader

### Flash layout

| Partition | Start | Size | Access |
| --- | ---: | ---: | --- |
| Bootloader | `0x0` | `0x20000` | read-only |
| firmware | `0x20000` | `0x760000` | writable, limit of the image |
| Storage | `0x780000` | `0x40000` | writable, `/etc/storage` |
| Config | `0x7c0000` | `0x10000` | writable, Padavan settings |
| Romfile | `0x7d0000` | `0x10000` | read-only; MAC address at `0xf100` |
| Rom | `0x7e0000` | `0x10000` | read-only |
| Factory | `0x7f0000` | `0x10000` | read-only; calibration, 2.4 GHz at `0x0`, 5 GHz at `0x8000` |

The stock firmware area is `0x20000–0x7bffff` (`0x7a0000` bytes). Padavan uses
its last `0x40000` bytes as Storage, so the image may have 7,733,248 bytes.
Config replaces the stock settings. The areas from `0x7d0000` hold the data of
this one router and are never written. The image check reads the compiled device
tree and fails when another partition is writable.

### Image format

The bootloader does not start the uImage (`.trx`) of the SDK. It wants a
512-byte TP-Link header of version 3 at `0x20000`:

| Offset | Value |
| --- | --- |
| `0x00` | header version 3, little-endian |
| `0x34`, `0x38`, `0x3c` | hardware ID `0x0c200004`, revision `1`, additional version `4` |
| `0x40` | MD5 of the file, with a fixed salt in this field |
| `0x68`, `0x6c` | load address and entry point, little-endian |
| `0x70` | firmware area, `0x7a0000` |
| `0x74–0x80` | offset and length of the kernel and of SquashFS |
| `0x84`, `0x88` | bootloader part, always `0`: the image never contains a bootloader |

The other numbers are big-endian. [tplink_image.py](../tools/mt7628/tplink_image.py)
makes the image from the TRX that already passed the checks, and then checks
the result from its bytes: header, hardware ID, addresses, MD5, both parts,
size limit, and that the recovery file ends before Config. The format follows
`mktplinkfw2` of OpenWrt.

`tp_recovery.bin` starts with 128 KiB that the bootloader skips and then fills
the whole firmware area. The other `.bin` is as long as its contents. The
Padavan web page takes only that file: it checks the hardware ID, the product
name, the lengths and the MD5, and refuses a TRX, `tp_recovery.bin` and images
of other routers.

### MAC addresses

The router has one address, at `0xf100` of Romfile. As in OpenWrt, LAN uses it,
WAN has +1, 5 GHz −1 and 2.4 GHz −2. The radio drivers get theirs through the
generated profile, so nothing is written to Factory. Padavan 3.4 instead wrote
addresses into the calibration area.

The Ethernet driver of the first images looked for the address at `0x28` of
Factory, as on Mi Router 4C, and did not start at all when there was none:
no LAN and no WAN, so the router could not be reached by cable. The board
file now names Romfile (`padavan,mac-partition`, `padavan,mac-offset`). On all
MT7628 boards a missing address no longer stops Ethernet: it starts with a
random one, and `rc` sets the final address. This was reproduced and checked in
an emulator only, not on a router.

## Other bootloaders

The port supports the stock bootloader only, by a decision of 2026-12-29. No
other bootloader is needed, and none may be written to the router. Breed was
part of the original task and is dropped: its
[official list](https://breed.hackpascal.net/) has no file for Archer C20, and
the general file for this SoC starts firmware neither at `0x20000` nor with a
TP-Link header of version 3.

### Reference for a future 16 MiB hardware variant

A [4PDA report and attachment](https://4pda.to/forum/index.php?showtopic=715256&st=4400#entry129643880) describe a separate Archer C20 v4 fitted with a Winbond W25Q128 SPI NOR. The attachment is a full 16,777,216-byte flash dump with Breed and Keenetic KN-1510 3.8.7. The report mentions device-specific MAC, serial and service fields. Use it as provenance for investigating the modification. Independently establish the flash map and preserve the target device's own data before designing an image.

- Forum archive: `archer+c20v4_KN-1510_stable_3.8.7.keenetik+city_breed_new.bin.zip`
- Archive SHA-256: `81c5cf5c39a636a5cc2b15ba98f668d0680de92571293844097fd364a158b5f6`
- Loader reference: [official Breed downloads](https://breed.hackpascal.net/). The supplied `breed_manual-en.docx` is a general English Breed manual from 2018. Its SHA-256 is `3f54f842e71c5c62aadc078cef33e3a2dea7ebcda886a74bb0ae5b516fc53768`.

The Padavan Classic images documented here still target stock TP-Link U-Boot on the 8 MiB board. Compatibility with the 16 MiB modification and Breed has not been evaluated.

## How the image is built

The board takes the WR1200JS recipe with the reduced services of
[pull request 184](https://github.com/Andrzej1973/padavan-classic-builder/pull/184).
The hardware half is in [tools/mt7628](../tools/mt7628), shared with
[Mi Router 4C](MI-4C-PORT.md#how-the-image-is-built): the same Ethernet driver
and the same MediaTek 2.4 GHz driver 4.1.0.0. New for this board:

- **5 GHz**: the vendor MT7610E driver that
  [SNR-CPE-ME1](SNR-ME1-PORT.md) uses, on the PCIe driver of the SDK;
- **`tplink.py`**: MAC addresses from Romfile and the check of the update file;
- **`tplink_image.py`**: the images above.

| Profile | Configuration | Compiled |
| --- | --- | --- |
| Standard | [archer-c20-v4.config](../.internal/firmware/boards/profiles/archer-c20-v4.config) | for size, `-Os` |
| Performance | [archer-c20-v4-performance.config](../.internal/firmware/boards/profiles/archer-c20-v4-performance.config) | for speed, `-O2` |

Both have the same services, chosen for Zapret2: Zapret2, IPSet, curl with
OpenSSL 3.5 for downloads over HTTPS, SSH access, Lua, DNS filters with regular
expressions, and English, Ukrainian and Russian pages. Ukrainian was added to
the set of pull request 184, because the shared page checks need its dictionary.

The current test configuration enables HTTP/3 in curl with ngtcp2.
The WebUI uses HTTP. Swap, ZRAM and Band Steering are disabled.
The `openssl` program is included at the request of a tester, for use over SSH;
Zapret2 does not need it.

Left out because of the flash: VPN, Shadowsocks, ZeroTier, Stubby, DoH, Privoxy,
QoS and CAKE, DDNS over HTTPS, zram, tcpdump, socat, iperf3 and vlmcsd. Not
possible on this hardware or with these drivers: USB, IoT,
hardware NAT, IPTV port and tagged WAN, 802.11v on 2.4 GHz, 802.11k and
802.11r on 5 GHz.

The first image was 537,495 bytes over the limit. It fits because of these
changes; none of them removes one of the services above:

- the kernel leaves out the modules of the services that the board does not
  have: file systems and code pages of USB drives, QoS, IMQ, IFB, WireGuard and
  the ciphers of IPsec (`SERVICES` in [kernel.py](../tools/mt7628/kernel.py));
- the VPN pages, their links and QR code scripts are gone, not only hidden;
- Performance compiles OpenSSL with `-O2` like the rest, not with `-O3`;
- the Performance kernel has no symbol names (`KALLSYMS`) and no copy of its
  configuration (`IKCONFIG`). The addresses in its crash log are named by
  `System.map.txt`, which the build keeps beside the image. Standard has both.

For a first test **Standard** is the better choice: more free space, and a crash
log that can be read directly.

## Historical Band Steering implementation

Earlier profiles included Band Steering with factory default off. Both
bands need the same name and password. Only the main network takes part; guest
networks do not.

Each radio keeps its own vendor code. The MT7628 driver has the generation of
MT7612E, a 32-byte message, and the service drives it with the MT76X2 protocol.
MT7610E has the older one with 24 bytes, the MT7610 protocol.
[prepare-steering.py](../tools/mt7628/prepare-steering.py) adds what the service
needs:

| Change | MT7628 | MT7610E |
| --- | --- | --- |
| answer whether a client has a permit | added | as on SNR-CPE-ME1 |
| confirm OFF, also before the first start | added | added |
| only the main network | added | added |
| no reports about probe requests | added | added |

Without the confirmed OFF the feature could not be turned on from the web page.
Without the last change the phones of the neighbours fill the 64 places of the
service, and it stops.

[steering-check](../tools/mt7628/steering-check) compiles the prepared steering
file of each driver for the build computer and lets the service work with them:
turning on, a client with a good and with a weak 5 GHz signal, a 2.4 GHz client,
a guest, 200 foreign devices, ageing and turning off. It runs whenever the sources are
prepared. It fails when either driver is left without these changes. It does not
replace a test with real clients on a router.

## Zapret2

Zapret2 is off by default. It needs a strategy: one of the five built-in ones,
which also needs a list of domains, or arguments of the user. All TCP and UDP
packets to the Internet then pass the queue 200 of `nfqws2`.

The first images of this board had a Zapret2 that could not start, because its
Lua library uses `goto` and `nfqws2` has Lua 5.1. The library is
[changed](ZAPRET2-SOURCE-BASE.md) for all boards.

[check-image.sh](../tools/zapret2/check-image.sh) starts `nfqws2` of the finished
image under QEMU with each built-in strategy, reads split TLS records with its
library, and checks the queue and the address sets of the kernel and `iptables`.
It does not show whether a strategy works against the blocking of a provider.

## Evidence

| Level | Result |
| --- | --- |
| Standard and Performance images, image checks, board ZIP and full 17-board bundle | passed, [run 52954617642](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52954617642), source SHA `e36a656d34a761ccee587c2c5d20187de38d68c2` |
| Standard and Performance images, image checks, ZIP | passed, [run 52599537655](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52599537655) |
| Preparation of all recipient boards with the shared changes | passed, [run 52599538613](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52599538613) |
| `nfqws2` of the packaged images with all five built-in strategies, QEMU | passed |
| Start, Ethernet, Wi-Fi, Band Steering, Zapret2 and settings on a router | not tested |

Run 52954617642 includes [PR #238](https://github.com/Andrzej1973/padavan-classic-builder/pull/238).
Both packaged kernel configurations contain `CONFIG_MTD_SPLIT_TPLINK_FW=y`.
All 49 entries in the board ZIP's `SHA256SUMS` match. The board ZIP SHA-256,
`3790d1f77f2e19ecaf2f382e0fac57ec6e9fca4b4aa839b7dbb8ff5dea69bccc`,
matches the shared bundle manifest.

| Profile | Web update, bytes | Free in the Padavan firmware window, bytes | TFTP recovery, bytes |
| --- | ---: | ---: | ---: |
| Standard | 6,715,635 | 1,017,613 | 8,126,464 |
| Performance | 7,083,823 | 649,425 | 8,126,464 |

Both web updates identify hardware `0x0c200004`. The two recovery files
start the matching update at `0x20000`, with a recovery-specific digest
and padding up to the stock Config boundary at `0x7c0000`.

The two earlier runs used revision `d7d8200e7767f02cb3ca5a9cd2f4ddbcf6a61eac`, Linux 4.4.302 and
the pinned SSP toolchain. The package is the artifact `archer-c20-v4-classic-two-images`, kept
until 2027-01-01. It holds `TL_C20-V4-Classic-build3-untested.zip`, SHA-256
`5fed9053082fde4a48b819f800f00aa1123faa8322f8a7ccc5cc1089dd396caa`.
The artifacts of the single profiles are kept until 2027-03-29.

The full-bundle run #54 also produced `TL_C20-V4-Classic-build4-untested.zip` (27,955,431 bytes, SHA-256 `3790d1f77f2e19ecaf2f382e0fac57ec6e9fca4b4aa839b7dbb8ff5dea69bccc`) inside the board artifact; the Actions artifact is retained until 2027-01-03.

| Profile | File | Bytes | Free of 7,733,248 | SHA-256 |
| --- | --- | ---: | ---: | --- |
| Standard | update `.bin` | 6,715,683 | 1,017,565 | `b4d73c5466be1a88b41c6a1ed46ee67b5e95c7cd08e317cec113dc59d33f8e1c` |
| Standard | `tp_recovery.bin` | 8,126,464 | — | `2ad105706dabeda38770ad7d3aff5d87b4d8796c9b186c9cac0e1c0dea8cfa84` |
| Performance | update `.bin` | 7,083,615 | 649,633 | `c546d43cd60b2be93abd9940a7396497d7278160449012c8ea3fe55d987eb2c5` |
| Performance | `tp_recovery.bin` | 8,126,464 | — | `73ed4b48124048b71f39c24addd153683b78c0f71ad6968ff56597e2b77051b5` |

`tp_recovery.bin` is larger, because it also holds the empty area in front of the
firmware; the firmware inside it is the same.

The workflow checks the effective kernel options, the device tree and its
writable areas, the services and pages in ROMFS, the switch plan of five
sockets, Band Steering in both drivers and its service, the absence of VPN pages
and USB, the TP-Link header and the size limit. The downloaded ZIP was checked
again outside the workflow: all 41 entries of `SHA256SUMS` match, both
files name hardware `0x0c200004`, and the
recovery file holds the update file at `0x20000`.

## Open questions

- Hardware: start from the stock bootloader, sockets, MAC addresses, both
  radios, LEDs, buttons and saving of settings.
- Band Steering with real clients: turning on and off from the web page, moving
  to 5 GHz, and networks for guests.
- A serial log with the revision, and a dump that confirms the flash map.

## Using the Classic profiles

**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

These images target TP-Link Archer C20 **v4** with the stock TP-Link
bootloader. Do not use them on v1, v2, v5 or another model.
No image has been started on a router. Have an SPI programmer or UART ready
before trying.

| File | Use it for |
| --- | --- |
| `tp_recovery.bin` | the first installation, through the TFTP recovery of the bootloader |
| `TL_C20-V4-Classic-….bin` | updates from the web page of Padavan |

- Take one profile. **Standard** is compiled for size, **Performance** for
  speed; the services are the same.
- First save the whole flash. The areas from `0x7d0000` hold the MAC address and
  the calibration of this one router. Keep the copy private and never use the
  copy of another router.
- TFTP recovery as OpenWrt describes it for v4: give the computer the address
  192.168.0.66 with mask 255.255.255.0, serve the file under the name
  `tp_recovery.bin`, connect it to a LAN socket, hold Reset, switch the router
  on and release Reset after about 7 seconds.
- The installation replaces the stock firmware and its settings. The
  bootloader, the MAC address and the calibration stay. To return, a stock
  image for v4 is needed.
- The largest accepted image is `0x760000` (7 733 248) bytes.
- The router has no USB port, so Classic has no printer or storage settings.
  IoT and Band Steering are absent from the current test configuration.
- Do not hold Reset while Padavan starts: the level at boot counts as released.
