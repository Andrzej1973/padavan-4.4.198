# Xiaomi Mi Router 3 with SPI flash port

This port is only for a Mi Router 3 whose NAND was replaced by a
16 MiB SPI chip. It is built with the shared MT7620 support described in the
[Mi Mini port](MI-MINI-PORT.md): every service, page and kernel option of
WR1200JS, with the hardware exchanged by [tools/mt7620](../tools/mt7620). The
repeater, printing and the list of absent features are the same as on Mi Mini.

## Hardware

| Part | Source in this port |
| --- | --- |
| MT7620A, one core, 128 MB RAM | [kernel options](../tools/mt7620/kernel.py) |
| 16 MiB SPI flash, firmware at `0x50000`, limit `0xF70000` | [device tree](../tools/mt7620/dts/mt7620a-padavan.dtsi), from the Padavan 3.4 profile |
| Ethernet: WAN on switch port 0, LAN1 on 4, LAN2 on 1, 10/100 Mbit/s | Padavan 3.4 profile |
| 2.4 GHz: MT7620A; 5 GHz: MT7612E | as on Mi Mini; the radio options of both 3.4 profiles are the same |
| USB 2.0, one port, power on GPIO 65 | [device tree](../tools/mt7620/dts/mt7620a-mi3-spi.dts) |
| LEDs and Reset | same pins as Mi Mini in the 3.4 profile |

## Using the Classic profiles

**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

These images target the Xiaomi Mi Router 3 with 16 MiB SPI flash and the Padavan
layout. **Do not install them on a factory Mi Router 3 with NAND.** Have a recovery method that works without the installed firmware, such
as an SPI programmer or UART. Before installing, save the Padavan settings and
copy the **Factory** and **Config** partitions; `cat /proc/mtd` lists their
numbers, for example `dd if=/dev/mtdN of=/tmp/factory.bin`.

- Standard provides the main and guest Wi-Fi networks.
- SQM adds CAKE, which starts disabled by default.
- Repeater: configure the connection to the main router on the Wi-Fi page in
  WISP mode, choose Wi-Fi as the Internet uplink on the WAN page, apply, save
  and reboot. For the automatic band configure both bands.
- Do not hold Reset while the router starts: the level at boot counts as
  released.

## Linux 4.4.302 image evidence

[CI build 73](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52185220936)
verified Standard and SQM from revision `801324becda78dc22bbe348a60760af79c2e8db7`.
The TRX sizes were 12,965,809 and 13,001,177 bytes, respectively.
The board ZIP and its internal checksums were verified locally. ZIP SHA-256:
`e69a29a0712463eeb6103dd5d89424513957fc8afd9a60fafd9a6c3256081bb8`.
