# Xiaomi Mi Router 3 port

This port is for the factory Mi Router 3 with 128 MiB NAND. A router with an SPI
chip instead needs the [SPI port](MI-3-SPI-PORT.md). It is built with the
shared MT7620 support described in the
[Mi Mini port](MI-MINI-PORT.md): every service, page and kernel option of
WR1200JS, with the hardware exchanged by [tools/mt7620](../tools/mt7620). The
repeater, printing and the list of absent features are the same as on Mi Mini.

## Hardware

| Part | Source in this port |
| --- | --- |
| MT7620A, one core, 128 MB RAM | [kernel options](../tools/mt7620/kernel.py) |
| 128 MiB NAND: Factory at `0xC0000`, firmware at `0x600000`, limit `0x1000000`, settings at `0x1600000` | [device tree](../tools/mt7620/dts/mt7620a-mi3.dts), from the Padavan 3.4 profile |
| Ethernet: WAN on switch port 0, LAN1 on 4, LAN2 on 1, 10/100 Mbit/s | Padavan 3.4 profile |
| 2.4 GHz: MT7620A; 5 GHz: MT7612E | as on Mi Mini; the radio options of both 3.4 profiles are the same |
| USB 2.0, one port, power on GPIO 65 | [device tree](../tools/mt7620/dts/mt7620a-mi3.dts) |
| LEDs and Reset | same pins as Mi Mini in the 3.4 profile |

## NAND driver

The 4.4 SDK has no NAND driver for MT7620. The port takes the driver of the
pinned Padavan 3.4 tree and [adapts it](../tools/mt7620/nand/ralink-nand-linux-4.4.patch):

- The partitions come from the device tree. All bad blocks are found before the
  first read.
- In every partition except RWFS the driver steps over bad blocks, as the boot
  loader does, and reports none. Linux 4.4 skips reported bad blocks of the root
  file system itself, so a report would shift the data twice.
- UBI manages the bad blocks of RWFS. A block that it marks as bad keeps the mark
  after a reboot; the 3.4 driver erased the mark while writing it.

[A test](../tools/mt7620/nand/check-nand.c) runs this code on a simulated chip in
every build: factory bad blocks, a failed erase and failed writes. It does not
cover the flash controller and its error correction.

## Using the Classic profiles

**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

These images target the Xiaomi Mi Router 3 with its factory NAND and the Padavan
layout for the small boot loader. The stock kernel at `0x200000` stays read-only
for recovery. Have a recovery method that works without the installed
firmware, such as UART. Before installing, save the Padavan settings and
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

[CI build 75](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52185319496)
verified Standard and SQM from revision `753fea24efd26c191e46dc31280865fd971f6c59`.
The TRX sizes were 13,191,411 and 13,227,009 bytes, respectively.
The board ZIP and its internal checksums were verified locally. ZIP SHA-256:
`b92b7c23cf471e463f90f1492a70dd7986d71d630240feb3c10680ac180cab0f`.
