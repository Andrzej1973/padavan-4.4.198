# ASUS RT-AC1200GU — Linux 4.4.198 port

**Status:** source profile and kernel CI in development. No firmware release.
**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

## Provenance and hardware inputs

- Exact Padavan SDK: `c25283e915a2a00a763774dd255b14aff997285e`. Its board catalog has no RT-AC1200GU entry. The existing WR1200JS Linux 4.4 kernel configuration supplies common MT7621 and radio selectors. The new model has its own firmware config, DTS and kernel config.
- The [Nilabsent donor manifest](../reference/boards/nilabsent-padavan-ng/SOURCE.json) pins the original ASUS board header and documents the board definition's hashes. The donor declares one USB port and MT7603E/MT7612E. [OpenWrt RT-AC57U v1 support](https://lists.infradead.org/pipermail/openwrt-devel/2019-July/023648.html) documents 128 MiB of RAM and 16 MiB of SPI NOR. The [OpenWrt image recipe](https://github.com/openwrt/openwrt/blob/v24.10.5/target/linux/ramips/image/mt7621.mk) lists RT-AC1200GU as an alternate model.
- The [OpenWrt DTS](https://github.com/openwrt/openwrt/blob/v24.10.5/target/linux/ramips/dts/mt7621_asus_rt-ac57u-v1.dts) supplies GPIO identities and polarities, WAN PHY 0, LAN switch ports 1–4 and Factory EEPROM offsets `0` and `0x8000`. The current Padavan DTS maps GPIO 48, 47, 41 and 43 to the power LED, USB LED, Reset and WPS. The separate Wi-Fi LED power control and actual port ordering still need verification.
- The Padavan donor reserves the final 256 KiB for Storage. The candidate DTS keeps this layout and caps firmware at `0xf70000` bytes starting at `0x50000`. Bootloader and Factory partitions are marked read-only. The Factory MAC locations reported by OpenWrt are `0xe000` and `0xe006` within Factory. Trace both through the matching Padavan driver and RC before claiming MAC preservation.
- The [ASUS stock firmware](https://www.asus.com/us/supportonly/rt-ac1200gu/helpdesk_bios/) version `3.0.0.4.380.10923` was inspected without installing it. Its 12,159,264-byte TRX matches the manufacturer’s MD5 `e2b0bc4da41db38018af3cf378a1d65b`; SHA-256 is `343fd8eb1af220b4d2a20c02eb9fd220268159166a4fbaec361d5a72ee41521b`. The stock header uses the uImage magic and includes the exact model string. The stock header and payload CRCs both pass. The stock load and entry addresses are `0x80001000` and `0x8000d1d0`. Header bytes 60–63 cannot be interpreted as a Padavan-style rootfs offset because that value exceeds the stock file size. The SDK Ralink packer instead uses load address `0x81001000` for MT7621 and the linked kernel entry. These are distinct image conventions. Stock loader acceptance and installation remain unverified.

## Build and verification

[Kernel workflow](../.github/workflows/rt-ac1200gu-kernel.yml) stages the independent board sources and checks the effective config, compiled DTB, MIPS kernel and both radio modules. Its artifacts are build evidence. The [first run](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50626573974) exposed a missing conntrack event notifier required by the enabled FULLCONENAT target. The ASUS kernel configuration now selects it, and CI checks that it survives Kconfig normalization.

The remaining release work is to assemble the full Classic image, audit the radio and Ethernet integration, verify firmware image identity, bounds and format, and package the checksummed software-validated image. Band Steering and isolated IoT require separate model-specific proof. Publish only once the image and release path pass the required checks.
