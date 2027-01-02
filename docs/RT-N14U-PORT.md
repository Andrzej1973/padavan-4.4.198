# ASUS RT-N14U port

Padavan Classic on Linux 4.4.302. Builder ID `rt-n14u`, product `RT-N14U`,
profiles Standard and SQM.

> **NOT TESTED ON HARDWARE.** No image of this port has been started on a router.
> Save the whole flash before any experiment.

## Hardware

| Item | Value | Evidence |
| --- | --- | --- |
| SoC and RAM | MT7620N, one MIPS core, 64 MiB | [Padavan 3.4 profile](../.internal/firmware/reference/boards/nilabsent-padavan-ng/trunk/configs/boards/ASUS/RT-N14U/board.h), [OpenWrt][dts] |
| Flash | SPI NOR, 16 MiB | Both |
| Radio | 2.4 GHz in the SoC, 2x2. No 5 GHz | Both |
| Ethernet | 10/100. WAN on switch port 0, LAN1 to LAN4 on ports 1 to 4 | Both |
| USB | One USB 2.0 port. Its power has no GPIO switch | Padavan 3.4 profile |
| LEDs, active low | WAN 40, LAN 41, USB 42, power 43, Wi-Fi 72 | Both. OpenWrt writes them as bank 2, pins 0 to 3, and bank 3, pin 0 |
| Buttons, active low | Reset 1, WPS 2 | Both |

## Flash map

| Partition | Start | Size | Access |
| --- | ---: | ---: | --- |
| Bootloader | `0x000000` | `0x030000` | Read-only |
| Config | `0x030000` | `0x010000` | Padavan settings |
| Factory | `0x040000` | `0x010000` | Read-only |
| firmware | `0x050000` | `0xF70000` | Image limit, 16,187,392 bytes |
| Storage | `0xFC0000` | `0x040000` | Padavan files |

This is the map of Padavan 3.4 for this router. OpenWrt starts the firmware at the
same address but has no Storage, so its firmware partition is longer. It also calls
`0x30000` the bootloader environment and keeps it read-only. Padavan stores its
settings there, as on the original Padavan firmware for this router.

## MAC addresses

The router stores one wired address, at Factory `0x18E`. Padavan uses it for LAN and
sets the last two bits for WAN. The shared MT7620 Ethernet driver read only `0x28`.
Without a valid address there, the driver would not start. It now takes the offset
from the device tree, and every build checks that `rc` uses the same one.

The radio data starts at Factory `0x0`, with the Wi-Fi address at `0x4`.

## Differences from the other MT7620 boards

- No PCIe and no MT7612E module.
- No Band Steering and no IoT profile.
- The WAN page offers Ethernet or Wi-Fi as the Internet source, and for Wi-Fi only
  2.4 GHz. There is no automatic choice of the band.
- Buffers and logs are sized for 64 MiB.

Standard and SQM have the services of the other MT7620 boards. Whether all of them
can run at the same time in 64 MiB is not measured. Enable only what you need.

## Open points

- The Padavan 3.4 history lists fixes for this router: stops of the Ethernet engine on
  chip revision 0203 and USB stops with Full Speed devices. This port uses other drivers
  for both. Watch for these faults in the first test.
- The stock bootloader and the ASUS rescue mode were not tried with this image.

## Checks

| Check | State |
| --- | --- |
| Source preparation, kernel options and device tree | Passed locally |
| Complete Standard and SQM images | Pending |
| Start, Wi-Fi, sockets, buttons, LEDs, USB, upgrade and recovery on a router | Not tested |

[dts]: https://github.com/openwrt/openwrt/blob/3ea6125c501e3adc81227cc69fb9e28eec69f2b8/target/linux/ramips/dts/mt7620n_asus_rt-n14u.dts
