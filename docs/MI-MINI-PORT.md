# Xiaomi Mi WiFi Mini (R1CM) port

Mi Mini takes every service, page and kernel option of WR1200JS. The
[recipient workflow](../.github/workflows/mt7621-recipient-firmware.yml)
replays the WR1200JS recipe, and [tools/mt7620](../tools/mt7620) exchanges the
hardware. Earlier development records are in the
[port status](mi-mini-port-status.md).

The kernel is [Linux 4.4.302](../.internal/firmware/overlay/padavan-4.4/ports/linux-4.4.302/README.md),
as in the WR1200JS release images. It has not been started on this router.

## Hardware

| Part | Source in this port |
| --- | --- |
| MT7620A, one core, 128 MB RAM | [kernel options](../tools/mt7620/kernel.py); every difference from WR1200JS has a recorded hardware reason, any other fails the build |
| 16 MiB SPI flash, firmware at `0x50000`, limit `0xF70000` | [device tree](../tools/mt7620/dts/mt7620a-padavan.dtsi), from the Padavan 3.4 profile |
| Ethernet: WAN on switch port 4, LAN1 on 1, LAN2 on 0, 10/100 Mbit/s | LEDE 17.01 driver; [`/dev/mtk_esw`](../tools/mt7620/mt7620_esw.c) reports link, speed and counters to the router services |
| 2.4 GHz: radio of the MT7620A | rt2860v2 of the pinned Padavan 3.4 tree, inside the kernel |
| 5 GHz: MT7612E | the WR1200JS module |
| USB 2.0, power on GPIO 65 | EHCI and OHCI; no xHCI in this chip |

## Differences from WR1200JS

Added:

- **Repeater.** The router can take its Internet from 2.4 or 5 GHz Wi-Fi. The
  band is chosen by hand or automatically. Every socket then serves the LAN.
- **LPR printing** and a list of network printers on the printer page.

Absent, removed from the pages and refused by the backend:

| Feature | Reason |
| --- | --- |
| IoT profile | it depends on the MT7603E driver |
| 802.11k/v/r on 2.4 GHz | rt2860v2 has no code for them; 5 GHz has all three |
| Hardware NAT | the module belongs to the MT7621 Ethernet driver |
| IPTV port, tagged WAN, hardware IGMP snooping | the LEDE switch driver has no support; the chip can do it, so these stay open tasks |
| Jumbo frames | the sockets are 10/100 Mbit/s |

The minimum and maximum client signal on the devices page needs an observer
that rt2860v2 does not have, so 2.4 GHz clients show the current value only.

## Using the Classic profiles

**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

These images target the Xiaomi Mi WiFi Mini (R1CM) with the 16 MiB Padavan
flash layout. An update from Padavan 3.4 and the stock Xiaomi loader have not
been tried. Have a recovery method that works without the installed firmware,
such as an SPI programmer or UART. Before installing, save the Padavan settings
and copy the **Factory** and **Config** partitions; `cat /proc/mtd` lists their
numbers, for example `dd if=/dev/mtdN of=/tmp/factory.bin`.

- Standard provides the main and guest Wi-Fi networks.
- SQM adds CAKE, which starts disabled by default.
- Repeater: configure the connection to the main router on the Wi-Fi page in
  WISP mode, choose Wi-Fi as the Internet uplink on the WAN page, apply, save
  and reboot. For the automatic band configure both bands.
- Do not hold Reset while the router starts: the level at boot counts as
  released.
