# TP-Link Archer C20 v4 on Padavan Classic

Port of Padavan Classic on Linux 4.4.302 to TP-Link Archer C20 v4: MT7628AN,
MT7610EN, 64 MiB DDR2, 8 MiB SPI NOR, five 100 Mbit/s sockets, no USB.

**NOT TESTED ON HARDWARE.** The board is in development: it is not in the
Builder catalogue, and its images are kept as Actions artifacts only. They are
made for the stock TP-Link bootloader. There is no image for Breed, see
[Breed](#breed).

## Which image for which bootloader

| Bootloader | Image | State |
| --- | --- | --- |
| Stock TP-Link U-Boot of v4 | `tp_recovery.bin` for the first installation, `TL_C20-V4-Classic-….bin` for updates from Padavan | built and checked in CI, not tested on a router |
| Breed | none | blocked, see [Breed](#breed) |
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

## Breed

No Breed image is built. Checked on 2026-12-29:

- The [official list](https://breed.hackpascal.net/) has no Breed for Archer C20.
  The general file for this SoC is `breed-mt7688-reset38.bin`: 1.1 r1337
  (2021-12-15, git-f9b74d0), 90,074 bytes, SHA-256
  `51f1c14cca89aeacb3b47c1f7bc1507186e19a6e9904f666da4287ce1740f373`, MD5 as in
  the `md5sum.txt` of the site. Its Reset button, GPIO 38, is the one of this router.
- It starts firmware at `0x30000`, `0x40000`, `0x50000` or `0x60000` and wants a
  uImage there. The stock layout has the firmware at `0x20000`.
- Its loader also reads TP-Link headers of versions 1 and 2, not version 3.
- Its layouts place the calibration at `0x30000`, `0x40000` or `0x50000`. On this
  router the calibration and the MAC address are at the end of the flash, and
  the Breed page limits an upload only by the end of the flash. An upload that
  is too long would destroy them.

**Blocker:** no Breed is confirmed on Archer C20 v4, and the available one can
start neither the stock layout nor its header. A Breed variant would need a
uImage at one of the addresses above, its own device tree and a smaller limit
that protects `0x7d0000–0x7fffff`, and a start log of this Breed on the router.
These facts come from the static contents of the file; it was not run.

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
| Standard | [archer-c20-v4.config](../.internal/firmware/boards/profiles/reference/archer-c20-v4.config) | for size, `-Os` |
| Performance | [archer-c20-v4-performance.config](../.internal/firmware/boards/profiles/reference/archer-c20-v4-performance.config) | for speed, `-O2` |

Both have the same services: HTTPS and SSH access, IPSet, Zapret2, curl with
QUIC, Lua, DNS filters with regular expressions, and English, Ukrainian and
Russian pages. Ukrainian was added to the set of pull request 184, because the
shared page checks need its dictionary.

Left out because of the flash: VPN, Shadowsocks, ZeroTier, Stubby, DoH, Privoxy,
QoS and CAKE, DDNS over HTTPS, zram, tcpdump, socat, iperf3 and vlmcsd. Not
possible on this hardware or with these drivers: USB, Band Steering, IoT,
hardware NAT, IPTV port and tagged WAN, 802.11v on 2.4 GHz, 802.11k and
802.11r on 5 GHz.

## Evidence

| Level | Result |
| --- | --- |
| Standard and Performance images, image checks, ZIP | not run yet |
| Start, Ethernet, Wi-Fi and settings on a router | not tested |

## Open questions

- Hardware: start from the stock bootloader, sockets, MAC addresses, both
  radios, LEDs, buttons and saving of settings.
- A serial log with the revision, and a dump that confirms the flash map.
- Breed, see [above](#breed).

## Using the Classic profiles

**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

These images target TP-Link Archer C20 **v4** with the stock TP-Link
bootloader. Do not use them on v1, v2, v5 or another model, and not with Breed.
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
  Band Steering and IoT are not included.
- Do not hold Reset while Padavan starts: the level at boot counts as released.
