# Phicomm K2P A1/A2 port

Padavan Classic on Linux 4.4.302 for the Phicomm K2P with the stock bootloader.
Builder ID `k2p`, product `K2P`, profiles Standard and SQM.

> **NOT TESTED ON HARDWARE.** No image of this port has been started on a router.
> Save the whole flash before any experiment.

Only for hardware A1/A2 with the MT7615D radio. Revision B and the K2P with a
USB port have other hardware and need their own ports.

## Hardware

| Item | Value | Evidence |
| --- | --- | --- |
| SoC and RAM | MT7621, 128 MiB | SDK `K2P/board.mk`, [original OpenWrt support](https://github.com/openwrt/openwrt/commit/a4c84b2d734f0cba40b3d0a2183dbf221e7356e5) |
| Flash | SPI NOR, 16 MiB | [OpenWrt device tree][dts] |
| Radio | One MT7615D on PCIe, 2x2 in each band at the same time (DBDC) | OpenWrt support commit, SDK `board.mk` |
| Ethernet | WAN on switch PHY 4, four LAN sockets | OpenWrt device tree, SDK kernel configuration |
| USB | None | SDK `BOARD_NUM_USB_PORTS=0` |
| LEDs | GPIO 13 (active high), 14 and 15 (active low) | Same in the SDK and OpenWrt device trees |
| Button | GPIO 3. Holding it resets the settings (`ez_action_long=15`) | Both device trees, SDK `defaults.c` |
| Serial console | 57600 8N1 | OpenWrt support commit |

The order of the sockets LAN1 to LAN4 is not confirmed. The port uses the SDK
order, PHY 3, 2, 1, 0. The current OpenWrt device tree numbers them the other way,
but its first versions had no socket labels. This affects only the pages where
a socket is chosen: WAN socket, IPTV and link status.

## Flash map

| Partition | Start | Size | Access |
| --- | ---: | ---: | --- |
| Bootloader | `0x000000` | `0x030000` | Read-only |
| BootEnv | `0x030000` | `0x010000` | Read-only |
| Factory | `0x040000` | `0x010000` | Read-only |
| permanent_config | `0x050000` | `0x050000` | Read-only |
| firmware | `0x0A0000` | `0xED0000` | Image limit, 15,532,032 bytes |
| Config | `0xF70000` | `0x010000` | Padavan settings |
| Storage | `0xF80000` | `0x080000` | Padavan files |

Three sources agree on the first five boundaries: the [OpenWrt device tree][dts],
a [partition table read from a router](https://ericclose.github.io/phicomm-k2p-Padavan.html)
and the [published K2P U-Boot source](https://github.com/jwangac/u-boot/tree/7f2a9afed0f4492aafa73e87da48e6962f6d11f5/Phicomm-K2P),
which reserves `0x30000 + 0x10000 + 0x60000` bytes before the kernel. It is not
confirmed that every stock loader was built from this source.

The SDK device tree has another map. Its firmware at `0x50000` overwrites
`permanent_config`, and its Config uses the environment of the bootloader.
`tools/prepare-k2p.py` therefore replaces it, and the build compares the
compiled device tree with the table above.

Config and Storage are inside the area that OpenWrt gives to the firmware. The
U-Boot source writes only the size of the uploaded file, but its separate erase
command clears the whole area. An upgrade through the bootloader can erase the
settings. An upgrade through the Padavan page does not touch them.

Settings and MAC addresses: the radio data starts at Factory offset `0x0`, LAN
uses `0xE000` and WAN `0xE006`. The SDK and OpenWrt use the same offsets.

## Radio

The port uses the unmodified MediaTek driver from the pinned SDK, `mt_7615e.ko`.
`ra0` and `ra1` are the main and guest networks of 5 GHz, `rax0` and `rax1` of
2.4 GHz. 802.11k/v/r, PMF and the signal thresholds are in the driver.

Two shared parts needed a change for one radio with two bands:

- **Connected devices.** The driver returns the stations of both bands to each
  query. Without a filter every device would be shown in both bands. Classic now
  keeps only the two networks of the requested band.
- **802.11r.** The driver joins the values of both bands. The SDK wrote one value
  per band, so the 2.4 GHz setting would have gone to the 5 GHz guest network.
  Now each band names both of its networks.

There is no Band Steering service and no IoT profile: both are made for MT7603E.

## Installation

The image is a uImage with the extension `.trx`. The OpenWrt support commit
describes the UART route: press 2 at power-on and load the file by TFTP. This has
not been tried with this image. Whether the stock web page accepts it is unknown.

Common Breed instructions for the K2P use Padavan images for `0x50000`. This
image is for `0xA0000`. Do not write it at another address.

## Checks

| Check | State |
| --- | --- |
| Kernel, `mt_7615e.ko` and device tree | Passed, [run 52608093610](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52608093610) |
| Root file system and kernel options | Passed, [run 52743895443](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52743895443) |
| Size measurement with the SDK flash map | 12,433,173 bytes, [run 52766077174](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52766077174) |
| Complete Standard and SQM images | Pending |
| Start, Wi-Fi, sockets, button, LEDs, upgrade and recovery on a router | Not tested |

[dts]: https://github.com/openwrt/openwrt/blob/3ea6125c501e3adc81227cc69fb9e28eec69f2b8/target/linux/ramips/dts/mt7621_phicomm_k2p.dts
