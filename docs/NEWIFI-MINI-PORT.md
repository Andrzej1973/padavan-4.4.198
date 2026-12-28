# Lenovo Newifi Mini port

This is the MT7620A model, also sold as Newifi Y1. Newifi D1 and D2 are
different boards. It is built with the shared MT7620 support described in the
[Mi Mini port](MI-MINI-PORT.md): every service, page and kernel option of
WR1200JS, with the hardware exchanged by [tools/mt7620](../tools/mt7620). The
repeater, printing and the list of absent features are the same as on Mi Mini.

## Hardware

| Part | Source in this port |
| --- | --- |
| MT7620A, one core, 128 MB RAM | [kernel options](../tools/mt7620/kernel.py) |
| 16 MiB SPI flash, firmware at `0x50000`, limit `0xF70000` | [device tree](../tools/mt7620/dts/mt7620a-padavan.dtsi), from the Padavan 3.4 profile |
| Ethernet: WAN on switch port 4, LAN1 on 1, LAN2 on 0, 10/100 Mbit/s | Padavan 3.4 profile; OpenWrt lists the same ports |
| 2.4 GHz: MT7620A; 5 GHz: MT7612E | as on Mi Mini |
| USB 2.0, one port | the 3.4 profile names no power pin, so the port has no software power switch |
| LEDs on GPIO 9, 50, 51, 52, 55, 72; one button on GPIO 11, active low | [device tree](../tools/mt7620/dts/mt7620a-newifi-mini.dts); the 3.4 profile and OpenWrt agree on the pins |

Two 2.4 GHz options follow the 3.4 profile of this board instead of Mi Mini:
transmit power compensation (`RTMP_INTERNAL_TX_ALC`) is on, and the new MAC
scheme for the guest network is off. The profile also sets amplifier and power
options for 5 GHz. In the 4.4 driver they apply only to the MT7620 radio, so
they have no effect on MT7612E and are not set.

## Using the Classic profiles

**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

These images target the Lenovo Newifi Mini (Y1) with the 16 MiB Padavan flash
layout. Have a recovery method that works without the installed firmware, such
as an SPI programmer or UART. Before installing, save the Padavan settings and
copy the **Factory** and **Config** partitions; `cat /proc/mtd` lists their
numbers, for example `dd if=/dev/mtdN of=/tmp/factory.bin`.

- Standard provides the main and guest Wi-Fi networks.
- SQM adds CAKE, which starts disabled by default.
- Repeater: configure the connection to the main router on the Wi-Fi page in
  WISP mode, choose Wi-Fi as the Internet uplink on the WAN page, apply, save
  and reboot. For the automatic band configure both bands.
- The only button is **WPS**, as in Padavan 3.4. Reset the settings in the web
  interface.

## Linux 4.4.302 image evidence

[CI build 67](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52184625498)
verified Standard and SQM at revision `580688f814b2d3db3303c9da3a2175e095c24034`.
The TRX sizes were 12,970,333 and 13,005,833 bytes, respectively.
The local board ZIP passed SHA256SUMS verification. Its SHA-256 is
`e823800658cb2833f2bf254f76c1ae3f0c8134b8e0ea1702eb5b9790124c9c3b`.
