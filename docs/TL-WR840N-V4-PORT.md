# TP-Link TL-WR840N v4 port

The first target is retail TL-WR840N v4 with 8 MiB SPI NOR and stock TP-Link
U-Boot. The historical Linaro replacement loader remains a separate
installation path.

**NOT TESTED ON HARDWARE.** No image of this port has started on a router.

## Builder recipe

Builder ID `tl-wr840n-v4`, product `TL_WR840N-V4`, for the stock TP-Link bootloader
only. [Standard](../.internal/firmware/boards/profiles/tl-wr840n-v4.config) is
compiled for size and
[Performance](../.internal/firmware/boards/profiles/tl-wr840n-v4-performance.config)
for speed; both have the same services. The recipe is the one of
[Archer C20 v4](ARCHER-C20-V4-PORT.md), which has the same SoC, flash layout and
bootloader, without the 5 GHz radio.

| Item | Value in the recipe |
| --- | --- |
| [Device tree](../tools/mt7628/dts/mt7628an-tl-wr840n-v4.dts) | firmware `0x20000` + `0x760000`, Storage `0x780000` + `0x40000`, Config `0x7c0000`. Bootloader, Romfile, Rom and Factory are read-only. |
| MAC address | Romfile `0xf100`, read by the Ethernet driver and by rc. LAN and Wi-Fi use it as it is, WAN adds 1, as in OpenWrt. |
| Calibration | Factory `0x0`, read-only: without valid data the radio stays off. |
| Sockets | Switch port 0 is WAN, ports 1 to 4 are LAN1 to LAN4, port 5 is off. This is the logical map of OpenWrt and Padavan 3.4. The labels on the case are not confirmed; a historical port needed a WAN/LAN4 correction. |
| LEDs and button | Power 36, LAN 41, WAN 43, Wi-Fi 44, Reset 38. The WPS LED (GPIO 37) is not used. |
| Radio | The MT7628 driver of the [Mi Router 4C port](MI-4C-PORT.md). |
| Image header | TP-Link v3: HWID `0x08400004`, HWREV `0x1`, HWREVADD `0x4`, as in Padavan 3.4 and OpenWrt. Retail images have HWREV `0x283`; images with `0x1` were accepted by the recovery of the stock bootloader according to the OpenWrt port. |
| Files | An update `.bin` for the web page of Padavan and `tp_recovery.bin` for the TFTP recovery. |

`tp_recovery.bin` starts with 128 KiB of zero bytes, as the historical recovery file
does, and replaces the whole stock firmware area: it erases the Storage of Padavan.
Do not use the update `.bin` in the stock web page; that page changes bytes of the
file (see the historical evidence below).

[check-wr840n-v4-write-boundaries.py](../tools/mt7628/check-wr840n-v4-write-boundaries.py)
runs the recovery command of the archived stock loader on a model of the flash, with
the historical file and with the largest file that the recipe allows. Bootloader,
Config, Romfile, Rom and Factory stay unchanged.

Each unit has its own MAC address and calibration. Make a full backup of the flash
before the first installation.

## Retail hardware contract

| Item | Evidence |
| --- | --- |
| Platform | MT7628 family, single 2.4 GHz radio, no stock USB port. The KB-6160 dump record names MT7628NN. |
| Reset and LEDs | Active-low reset GPIO 38. Active-low LEDs: power 36, LAN 41, WAN 43, WLAN 44, WPS 37. GPIO 37 is an LED in the OpenWrt DTS, with no separate WPS button described. |
| Ethernet | OpenWrt sets switch port mask 0x3e. Verify the mapping from logical switch ports to the physical WAN/LAN jacks before image admission. The historical Padavan port needed a WAN/LAN4 correction. |
| Primary MAC | Absolute flash offset 0x7df100. |
| Radio EEPROM | Absolute 0x7f0000, length 0x400. Agrees across the OpenWrt binding, OEM module flash-mode code and a stock UART log. Verify the adapted driver preserves calibration. |
| Stock image header | TP-Link v3 at 0x20000. Retail dump fields: HWID 0x08400004, HWREV 0x283, HWREVADD 0x4. Preserve version fields as evidence and verify loader acceptance independently. |

OpenWrt v24.10.0 references: [board DTS](https://github.com/openwrt/openwrt/blob/v24.10.0/target/linux/ramips/dts/mt7628an_tplink_tl-wr840n-v4.dts),
[shared flash layout](https://github.com/openwrt/openwrt/blob/v24.10.0/target/linux/ramips/dts/mt7628an_tplink_8m.dtsi),
[image recipe](https://github.com/openwrt/openwrt/blob/v24.10.0/target/linux/ramips/image/mt76x8.mk).
The [KB-6160 dump record](https://remont-aud.net/dump/planshety_i_ehl_knigi/tp_link/tp_link_wr840n_v4_shassi_main_board_kb_6160/466-1-0-52607)
describes the retail build 170407. Its examined archive SHA-256 is
97272f8475f434b294fca4ff752351cd6543046d2ea7e52577d31c96950892a2.

## Flash boundaries

| Region | Start | End (exclusive) |
| --- | ---: | ---: |
| Stock boot | 0x000000 | 0x020000 |
| Stock firmware | 0x020000 | 0x7c0000 |
| Stock config | 0x7c0000 | 0x7d0000 |
| Factory data including MAC and radio EEPROM | 0x7d0000 | 0x800000 |

The Padavan layout reserves the last 0x40000 bytes of the stock
firmware region for Storage, leaving an image limit of
0x760000 bytes. Establish loader erase behavior before claiming Storage
persistence. Boot and factory data must remain protected.

## Static recovery evidence

Two 8 MiB archives, the KB-6160 retail dump above and
`tpl-tl-840v4(dump).zip`, contain identical first 128 KiB
(SHA-256 `bbe40804086a54b03f906f13a394cef4615de046d34e2d9933e1eeb5a48b5af1`).
The second archive SHA-256 is
`30de488716c73a59bf5bffaadd678388125852055f75c84a90b2d6e4d103c627`.
The loader reports U-Boot 1.1.3, April 7, 2017. Its embedded TFTP
recovery string names `tp_recovery.bin` and specifies erase and copy
from flash offset `0x20000` for `0x7a0000` bytes. The arithmetic
end is `0x7c0000`, exclusive. If executed as encoded, this covers
the proposed Storage window `0x780000–0x7bffff`. Treat stock TFTP
recovery as potentially destructive to Padavan settings.

The supplied v4/v5 modified U-Boot archive has SHA-256
`ca6e65bb4992991ecfbf558dc7ac488796cb58e3cc3edce43e722a0c1bd60c94`.
Both v4 binaries are 128 KiB and match their companion MD5 entries.
The 8 MiB variant encodes the same recovery window as the retail
dumps. The 16 MiB variant encodes a length of `0xfa0000` from the
same start, ending at `0xfc0000`. The same archive's v5 8 MiB
loader encodes a length of `0x7c0000` from `0x020000`. On the
retail v4 map shown above, its exclusive end of `0x7e0000` would
include both stock Config and the first factory block, including the
MAC at `0x7df100`. The binary SHA-256 is
`6a4effb1980e30acaba92039b1180d4d6c4d202ed8ee09f0a8f1941a77e028f1`.
Keep these samples separate from the stock
recipe and from the Linaro loader. Archive names and checksums identify
the samples but establish neither hardware compatibility nor provenance
as Linaro builds.

These are static strings. Confirm the active recovery path, header checks,
actual erase/write addresses and preserved factory contents on the exact
retail revision before admitting a flashable image. The 16 MiB and
Linaro layouts each need independent evidence.

### Device-specific data in the two retail dumps

The stock firmware ranges also match byte for byte. Stock Config differs
at 32,984 of 65,536 bytes, and Factory differs at 31 of 196,608 bytes.
The primary MAC field differs at 3 of 6 bytes, and the 0x400-byte radio
EEPROM area differs at 24 bytes. Preserve each unit's own Config and
Factory backup and compare those regions before and after any authorized
first-install or recovery test. A donor dump cannot substitute for that
backup. This comparison records byte counts and omits the raw identifiers
and calibration values.

## Retail OEM update layout

The 170407 RU update in `840v4.zip` is `0x7c0200` bytes
(SHA-256 `50471b3b1adf048052df3969e9932ab922c6b67daa6a31999977fee941bbf5e4`).
Byte-for-byte comparison with the KB-6160 retail dump gives these
half-open file ranges.

| Update file range | Content | Corresponding flash range |
| --- | --- | --- |
| `[0x0, 0x200)` | Outer TP-Link v3 header | Wrapper metadata |
| `[0x200, 0x20200)` | Complete stock loader | `[0x0, 0x20000)` |
| `[0x20200, 0x7c0200)` | Stock firmware, including its inner header | `[0x20000, 0x7c0000)` |

The inner firmware payload has SHA-256
`ab4b4ebc0e984aca1617ed3bd7218f43ac39b3aef00c8ce55193a3a2d7794c2a`.
It matches the entire firmware interval in both retail dumps. Replacing
just `[0x020000, 0x7c0000)` in a copy of either dump with that payload
reproduces the original dump byte-for-byte, with each unit's loader,
Config and factory regions retained. This is an offline comparison.
This comparison identifies the contents of the OEM update. The actual
write behavior of the OEM web updater and TFTP recovery still needs
separate evidence before choosing a first-install format.

### OpenWrt TFTP reference

The [OpenWrt v24.10.0 WR840N v4 recipe](https://github.com/openwrt/openwrt/blob/v24.10.0/target/linux/ramips/image/mt76x8.mk#L769-L781)
prepends 128 KiB to its factory-format image for TFTP. The supplied
historical recovery sample starts with exactly 128 KiB of zero bytes,
followed by a TP-Link v3 image of `0x7a0000` bytes. Its total file size
is `0x7c0000`. These offsets agree with the skip and copy lengths in the
retail U-Boot recovery string. The OEM web update instead has an outer
header and carries actual bootloader bytes. Keep those file types distinct
and validate the execution and accepted hardware revision on the target.

### Historical first-install hardware evidence

The [original LEDE port commit](https://lists.infradead.org/pipermail/lede-commits/2017-June/004252.html)
reports that the stock web updater rewrites the additional hardware-version
field at file offset `0x2023c` before flashing. That offset lies in the
inner header of the OEM update examined above. A single-header third-party
image can instead be corrupted in its kernel even if accepted by the GUI.

The same report confirms that the tested U-Boot TFTP route skips the first
128 KiB and writes `0x7a0000` bytes at flash offset `0x20000`. This
corroborates the retail binary evidence. Use stock U-Boot TFTP as the
candidate first-install route for the retail 8 MiB board. Approval still
requires a test of the actual Padavan image on the exact revision.

## Historical Padavan 3.4 and Prometheus evidence

The [pinned Prometheus mirror](https://github.com/lekswrt/padavan-ng-rt-n56u-xiaomi-prometheus-openwrt/tree/afaa72a1ac83b2dd0bf6a4f51fe1bf1f5d061295)
includes the `TL_WR840N-V4` target. Its board recipe uses TP-Link v3,
`8Mmtk`, HWID `0x08400004`, HWREV `0x1` and HWREVADD `0x4`.
The Linux 3.4 profile selects MT7628, 8 MiB flash, the MediaTek
MT7628 AP driver and flash EEPROM. These profile and packaging settings
are historical evidence for the 4.4.302 port, not a kernel replacement
or proof that the driver source matches the stock 170407 module.

### What can be reused from Prometheus

Use the pinned tree as a source of **board and packaging evidence**, plus a
checklist for the port. Do not transplant its old kernel or driver binaries.

- [WR840N v4 board recipe](https://github.com/lekswrt/padavan-ng-rt-n56u-xiaomi-prometheus-openwrt/blob/afaa72a1ac83b2dd0bf6a4f51fe1bf1f5d061295/trunk/configs/boards/TPLINK/TL_WR840N-V4/board.mk):
  TP-Link v3 header, `8Mmtk`, HWID `0x08400004`, HWREV `0x1`,
  HWREVADD `0x4`, and `BOARD_WR840N`. Compare every value with the
  retail stock image before using it. In particular, the examined retail
  header records HWREV `0x283`, not Prometheus's `0x1`; this discrepancy
  must be explained from the header format and target revision rather than
  copied over.
- [WR840N v4 board header](https://github.com/lekswrt/padavan-ng-rt-n56u-xiaomi-prometheus-openwrt/blob/afaa72a1ac83b2dd0bf6a4f51fe1bf1f5d061295/trunk/configs/boards/TPLINK/TL_WR840N-V4/board.h):
  cross-checks reset GPIO 38, power LED 36, LAN LED 41, WAN LED 43,
  WLAN LED 44, 2.4 GHz-only operation and 2T2R antenna declarations.
  Use these as independent cross-checks against the retail DTS/dump and
  physical board; the current retail hardware contract remains authoritative.
- [WR840N v4 profile](https://github.com/lekswrt/padavan-ng-rt-n56u-xiaomi-prometheus-openwrt/blob/afaa72a1ac83b2dd0bf6a4f51fe1bf1f5d061295/trunk/configs/templates/tplink/tl_wr840n-v4.config):
  provides a historical MT7628 target profile, Wi-Fi driver selector 4.0,
  and an inventory of optional userspace features (IPSet, CIFS, tcpdump,
  Dropbear, OpenVPN, HTTPS/SFTP and xUPNPd). Re-evaluate each feature against
  the Builder's own package set, support status and 8 MiB image budget.
- [Prometheus Ralink Kconfig](https://github.com/lekswrt/padavan-ng-rt-n56u-xiaomi-prometheus-openwrt/blob/afaa72a1ac83b2dd0bf6a4f51fe1bf1f5d061295/trunk/linux-3.4.x/ralink/Kconfig)
  distinguishes MT7628 AP mode and flash-backed EEPROM. Its default
  `RT_FIRST_IF_RF_OFFSET` is `0x40000`. This is not the documented OEM
  absolute radio EEPROM address `0x7f0000`; do not reuse the Prometheus
  default. Determine how the old image maps that offset, then independently
  derive and test the Builder's MTD-relative read address for the protected
  OEM `radio` region.
- The pinned [Prometheus MT7628 EEPROM implementation](https://github.com/lekswrt/padavan-ng-rt-n56u-xiaomi-prometheus-openwrt/blob/afaa72a1ac83b2dd0bf6a4f51fe1bf1f5d061295/trunk/proprietary/rt_wifi/rtsoc/4.1.X.X/mt7628/embedded/common/ee_flash.c)
  reads a 0x400-byte EEPROM window from its configured flash offset. Its
  invalid-EEPROM path resets/defaults the image and calls the flash write
  routine to write the EEPROM back. **Do not carry this write-back/fallback
  behavior into the Builder.** The WR840N v4 Builder must read the same
  physical unit's OEM calibration without modifying Factory/EEPROM, and
  fail safely if that data is absent or invalid.
- Reuse the idea of explicit per-board recipes, reproducible build metadata,
  toolchain setup, optional feature selection, archive selection and
  backup/recovery checks. Prometheus's interactive scripts also perform
  device-flashing operations; do not copy those operations into CI or a
  Builder workflow without an independently verified flash contract.

Prometheus is based on Linux 3.4 and its MT7628 Wi-Fi implementation lives
under `trunk/proprietary/rt_wifi`. It is historical comparison material,
not a ready-made Linux 4.4.302 driver.

The [published Prometheus project conditions](https://4pda.to/forum/index.php?showtopic=714487&st=19200)
restrict use of the **Prometheus build script** with proprietary modules and
distribution of ready-made builds for non-ASUS devices. Padavan Classic
Builder uses its own build system and does not invoke that script. Under the
Builder's project policy, Prometheus-derived Wi-Fi code may be studied,
modified, adapted and used in local internal builds. The resulting firmware
images containing these components for non-ASUS devices are `local-only`:
do not publish or distribute them through Releases, public Actions Artifacts,
Packages, attachments or public download links.

Keep proprietary source, binary blobs, modules and derived patches out of
the public repository. Preserve source provenance, copyright and NOTICE
information in the internal working copy. This is the Builder's explicit
development model: **modify and use components internally; do not distribute
the finished firmware images containing them**.

This restriction is not a reason to stop the whole WR840N port: continue
board integration, Ethernet/LED/switch work, image formats, flash-boundary
checks, Factory read-only handling, package sizing and CI in parallel.

The [2018 Padavan 3.4.3.9L-099 discussion](https://4pda.to/forum/index.php?showtopic=786959&st=1320)
describes a TP-Link-format update binary and a TFTP variant with 128 KiB
of zero padding. The [3.4.3.9L-101 package description](https://4pda.to/forum/index.php?showtopic=786959&st=4000)
lists separate Padavan TFTP first-install, Padavan WebUI update and stock
TFTP recovery files. This is precedent for keeping these roles separate
under stock U-Boot. The [older Prometheus VM procedure](https://4pda.to/forum/index.php?showtopic=786959&st=1120)
that extracts a replacement U-Boot and uses ASUS Firmware Restoration
is a different installation route. Do not mix its TRX with the
stock-loader recipe.

### Padavan 3.4.3.9L-102 stock-loader format reference

The owner-supplied historical Padavan archive contains a 6,160,388-byte
update BIN and `build.config`. The BIN begins with a TP-Link v3 header
and records HWID `0x08400004`, HWREV `0x1`, HWREVADD `0x4` and zero
bootloader offset/length. BIN SHA-256:
`3da177b379e7a7702f186b929387b41ee0ed8079b005af60d7cade57b460e318`.
The header fields match the pinned Prometheus board recipe. The archive
has no separate TFTP image, and its contents alone do not establish
acceptance by the OEM web updater or authorship by Linaro.

Use the historical BIN as a format fixture for the Padavan update path.
For first installation under stock U-Boot, use the separate historical
TFTP fixture and its 128 KiB prefix and `0x7a0000` payload window. Compare
both formats independently before enabling the Linux 4.4.302 package.
The Linaro replacement-loader route below has its own recovery contract.

The existing TP-Link v3 parser confirms a valid salted header checksum
for both fixtures, a declared firmware window of `0x7a0000`, kernel
payload offset `0x200` and load address `0x80000000`. The Padavan update
uses entry `0x80248260` and rootfs offset `0xf3b00`. The historical
OpenWrt TFTP payload uses entry `0x80000000` and rootfs offset `0x17a488`.
The recovery wrapper's leading 128 KiB are all zero. The board record sets
`recovery_prefix_byte` to `0x0`, so the Builder writes the same prefix; other
boards keep `0xff`. The Builder uses the entry address of its own kernel.

## Linaro U-Boot and ASUS Firmware Restoration variant

Track this as a separate 8 MiB board variant for a future Linux 4.4.302
TRX. The historical workflow used the WR840N v4-specific Linaro U-Boot
and ASUS Firmware Restoration for the first Padavan image. Forum posts
identify the Prometheus VM profile as
`uboot/mips/profiles/tplink_wr840n-v4/` and indicate that the binary
was accompanied by a checksum. The author linked the
[tplink_prometheus source branch](https://github.com/Linaro1985/padavan-fw/commits/tplink_prometheus),
which currently returns HTTP 404. See [the author's report](https://4pda.to/forum/index.php?showtopic=786959&st=1100)
and [the reported profile path and port check](https://4pda.to/forum/index.php?showtopic=786959&st=1160).

The U-Boot Builder now has an experimental `wr840n-v4` / 8 MiB source-build
recipe using the pinned TP-Link GPL archive, both retail `WR840NV4`
configuration files and the [flash-protection patch](BUILD-U-BOOT.md).
This makes a candidate source build selectable in the U-Boot workflow. It does
not enable a flashable firmware or first-install package.

Before producing an installable artifact:

1. Build our own WR840N v4 loader from pinned sources with the
   [U-Boot Builder](BUILD-U-BOOT.md). Use the corrected Linaro loader
   and its checksum as comparison evidence if recovered. The separately
   inspected 8 and 16 MiB modified TP-Link loaders have no established
   identity with that build.
2. Confirm the loader partition, TRX start, erase and write bounds,
   recovery Ethernet port and protected Factory regions against the
   matching historical TRX and the exact device. Do not copy offsets from
   the stock TP-Link layout by assumption.
3. Build the matching Linux 4.4.302 TRX with the existing Builder and
   verify its image size, header, checksum and flash bounds. Keep the
   loader and TRX separately identified with their compatible revisions.
4. Qualify ASUS Firmware Restoration and rollback on a physical retail
   v4 unit with its own verified flash backup and hardware recovery
   available. Record boot, Ethernet and calibration preservation before
   offering an installation procedure.

Status: source, configuration and protection patch are pinned and compile
locally; CI build and artifact checks are pending. The project-built
loader's flash contract, recovery route and hardware validation are still
required before any installation use.

## Wired kernel probe CI

[Run 53286398077](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/53286398077)
passed for `efe7e5192fafd01d9ce7f5cf308cf9a6f4b232a9` with
`wr840n_kernel_probe=true`. The job compiled the kernel, verified the
embedded read-only DTB and historical recovery bounds, and checked that
the size and speed presets select the same packages. The mt76 radio
firmware step was skipped. This run establishes compile and static
checks. A packaged Linux 4.4.302 image and physical boot remain pending.

## Next validation

The OEM Wi-Fi source tree is present in the pinned GPL archive, but the
available evidence does not tie it to the retail `mt_wifi.ko`. Continue the
source-to-binary comparison and adapt the matching OEM driver lineage for
Linux 4.4.302 in the Builder's internal workflow. Keep the driver integration
pending only until the technical source match and kernel port are complete.
This does not suspend the wider WR840N port: continue board,
Ethernet/switch/LED, image-format, U-Boot-boundary, Factory read-only,
package-sizing and CI work in parallel. Do not substitute another radio
driver or claim the target Wi-Fi-ready before it is validated.

The same archive contains vendor U-Boot source and a WR840NV4 board config.
The config lacks an explicit 8 MiB flash size and protected Config/Factory
sizes; the generic `erase linux` path can therefore extend to the chip end.
Do not use the generated config unchanged. Before adding a recipe to the
manual U-Boot Builder, pin the archive, correct and verify all flash-write
ranges, and check that Config/Factory and the bootloader remain protected.

In parallel, complete the stock-loader contract from pinned source and
independent image/recovery evidence: verify header checks, erase/write ranges,
and preservation of Config and Factory data for the exact retail v4 revision.
The isolated read-only kernel probe can be verified before admitting a
flashable image. [CI run 53173079701](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/53173079701)
at revision `78ba0c95af4534103356f9ab6c9fb0cbf71f6890` linked Linux
4.4.302 with the WR840N v4 DTB, verified the disabled WMAC and read-only
partition map, and checked that both profile presets select the same
services. Physical switch mapping and the size and speed of the two
full firmware profiles still require verification. Keep the stock TP-Link recovery wrapper and any future Linaro TRX as
distinct outputs.

## OEM radio source and loader evidence

TP-Link's [TL-WR840N v4 support page](https://www.tp-link.com/nordic/support/download/tl-wr840n/v4/)
links the [GPL archive](https://static.tp-link.com/resources/gpl/TL-WR840N_V4_GPL.tar.gz).
The checked archive is 226,711,205 bytes, SHA-256
`b2542a0e1ac4c10357e924b5b8029d1c38ea3fafb728b747b45f03998cdcf8ba`,
and MD5 `8489ca64a83bb4fbd1588f524a10333c`. Its board config selects the
MT7628 CPU and integrated switch (`INCLUDE_CPU_MT7628=y`,
`INCLUDE_SWITCH_MT7628=y`), enables the Ralink WLAN family and disables
5 GHz and dual-band operation. This identifies the OEM SDK configuration,
not the compiled radio object or its EEPROM access routine.

The archive contains an `rt2860v2` AP source tree under Linux 2.6.36,
including Makefile, Kconfig and chip/common sources. This does not yet prove
that these files produced the retail `mt_wifi.ko` identified below. The
source tree has family-specific branches and has not been matched to the
retail module's build configuration, symbols and exact revision. A source
header marks this as a proprietary/vendor component. Record its origin and
preserve attribution in the internal working copy. The project policy allows
internal modification and adaptation; do not place the proprietary source
or resulting binary in the public repository.

### Vendor U-Boot source and flash-write range

The same archive includes `mtk_ApSoC_4320/Uboot`, with
`WR840NV4_config` and `WR840NV4_autoconf_h`. They select MT7628 ASIC,
SPI flash, `TP_MODEL_WR840NV4` and `TEXT_BASE=0xBC000000`, but do not set
`ON_BOARD_8M_FLASH_COMPONENT` or explicit Config/Factory sizes.

In `include/configs/rt2880.h`, the generic defaults are a 0x20000-byte
bootloader and zero Config/Factory sizes. The `common/cmd_flash.c`
`erase linux` command calculates its end from the detected flash size minus
those configured sizes. With an 8 MiB flash and the generated defaults, the
range starts at `0xBC020000` and ends at `0xBC7FFFFF`, including the
retail Config/Factory tail at offsets `0x7C0000–0x7FFFFF`. This is a
source-derived risk, not proof that the retail TFTP recovery path invokes
that command. The generated configuration is not safe to use unchanged.
A candidate recipe needs a reviewed board-specific patch and checks for every
flash-writing path, environment handling and protected region before an
artifact can be considered for installation.

The archive also has a separate SPI write path in `drivers/spi_flash.c`.
Its size check compares the payload length with the capacity minus the
configured reservations. A board recipe needs to check the destination
and the entire sector range of each firmware operation against
`[0x020000, 0x7c0000)`. Keep `[0x000000, 0x020000)` and
`[0x7c0000, 0x800000)` outside that path. The current Padavan proposal
reserves Storage at `[0x780000, 0x7c0000)`, so an ordinary Padavan update
must also stop at `0x780000`. The two limits serve different operations.
For acceptance, verify rejection of writes across each limit and compare
the preserved regions byte for byte on a disposable flash image before
requesting a hardware recovery test.

A read-only inspection of the KB-6160 retail dump located the SquashFS at
flash offset `0x160000`. The shipped WLAN module is
`lib/modules/kmdir/kernel/drivers/net/wireless/mt_wifi_ap/mt_wifi.ko`
(2,451,060 bytes, SHA-256
`d843e0ff6d97fa47793d89a57dd7289f0388de1586f8ea80e05142743e771aa5`).
Its metadata declares GPL, a dependency on `raeth` and vermagic
`2.6.36 mod_unload MIPS32_R2 32BIT`. Symbols include
`rtmp_eeprom_of_platform`, `RtmpFlashRead` and `rtmp_ee_flash_read`.
This identifies the OEM module and its flash EEPROM support. Source-to-binary
correspondence and compatibility with Linux 4.4.302 remain open. The binary was inspected without loading
or adding it to the repository.

The same OEM rootfs ships a 512-byte
`/etc/MT7628_EEPROM_20140317.bin` (SHA-256
`d6c27892a66253b138fbdd41177b5da17772b9659951dbcf6cb2bea72155838b`).
The module references that exact path and contains the string `Factory`
and references to the named MTD access functions. ELF relocations in `RtmpFlashRead` resolve both the `Factory` string and the call to `ra_mtd_read_nm`, confirming the named partition for this helper. The separate flash-mode path and its runtime evidence are described below.
When the 512-byte file is used remains unverified. Preserve device calibration
and verify the active path independently before adapting it.

The vendor SDK implementation of `ra_mtd_read_nm` in
`drivers/mtd/maps/ralink-flash.c` resolves the MTD device by name
and passes `from` unchanged to that device's read operation. The
offset for this API is relative to the selected MTD partition. Do not
substitute the absolute flash address from the OpenWrt DTS into this
API. Verify the OEM MTD partition base and the caller's relative offset
separately before treating a derived absolute address as confirmed.

The OEM module's EEPROM mode selector binds the flash mode to
`rtmp_nv_init`. In that function, MIPS instructions load `0x7f0000`
and `0x400` as the second and third arguments to the relocated
`spiflash_ioctl_read` call. Both Ralink SPI implementations in the
vendor SDK take a buffer, absolute flash offset and length in that
order. This is a separate path from the named MTD helper and confirms
that the OEM flash-mode initializer reads the same calibration window
as the OpenWrt DTS. A [published WR840N v4 stock UART log](https://4pda.to/forum/index.php?showtopic=786959&st=160)
independently reports flash mode, a successful 0x400-byte read at
`0x7f0000` and EEPROM chip ID `0x7628`. The OEM MTD map in that
log names the three protected 64 KiB regions after Config `romfile`,
`rom` and `radio`, starting at `0x7d0000`, `0x7e0000` and
`0x7f0000`. It also reports a six-byte MAC read at `0x7df100`.
This corroborates the OEM runtime calibration address on the reported
unit. The log does not establish when the bundled EEPROM file is used
or validate a Padavan image on the target unit.

The inspected GPL archive has `rt2860v2_ap`, `rt2860v2_sta` and
`rt2860v2` trees, but no entries named `mt_wifi` or `mt_wifi_ap`.
Two comparison leads are the
[MT7628 p4rev-120395 mirror](https://github.com/dcboy/mt7628-p4rev-120395/tree/f1043a07e49381a633c65c718e09c61cdaf2788c)
and the [MT7628AP port extracted from rt-n56u](https://github.com/fastcoding/mt7628ap/tree/4de14bb72d99c44770ce0a14c5834654d3f28224).
Neither has been matched to the OEM binary or approved for integration.
Use them only to compare driver interfaces and identify the original
source. Keep the port gated on provenance and the board's EEPROM mapping.

Both pinned trees contain `rtmp_eeprom_of_platform` and pass a
runtime-selected flash offset to `RtmpFlashRead`. These shared symbols
do not identify the TP-Link build. The p4rev-120395 tree also contains
`MT7628_EEPROM_20140317.bin`, but its SHA-256
`ebe9c4251c3693a77c010e4c18e5c7e56b13b889b1fcc3519b0d579136877be9`
differs from the identically named OEM file. Do not substitute that
file for the OEM reference or for unit-specific calibration.

The inspected retail 170407 module defines `MT7628_e2_FirmwareImage`
and `MT7628_FirmwareImage`. Both 64,560-byte ELF objects are identical,
with SHA-256
`886131e7d8f3e1d575343ca1db1885ecc8dd6e9738472d2a83614a3930bdb82d`
and embedded build timestamp `20161213152835`. The same timestamp and
size appear in published logs for other TP-Link MT7628 boards, including
the [WR840N v5](https://gist.github.com/robimarko/fee92c5f5b452bc77c909630431a2dbd).
That is a lead for this MCU firmware generation, not evidence that the v5
driver or flash layout can substitute for the v4. No complete MCU blob from either comparison
tree matched bytes inside that module. The p4rev-120395 E2 blob carries
`20150211175503`; the fastcoding E2 blob carries `20151201183641`
and is 63,888 bytes. The latter date and size agree with the older
published UART log, but that is evidence for an older firmware generation,
not a source-to-binary match for the inspected retail module.

[TP-Link GPL Code Center](https://www.tp-link.com/in/support/gpl-code/?model=TL-WR840N)
lists TL-WR840N at model level and identifies `GPL@tp-link.com` as
the channel for missing source materials. The checked listing did not
identify a separate RU 170407 package matching the inspected module.
Identify the request by retail TL-WR840N v4 KB-6160, RU 170407, Linux
2.6.36, the module SHA-256 above and its MCU build timestamp. Ask for
the matching module sources, build configuration and applicable notices.

The independently inspected OpenWrt recovery file from
`wr840n_openwrt_luci.7z` has SHA-256
`5c387fbd14725051c6022a6a48c5ccfad4e075f9043a63a1c061542b601102d1`.
Its TP-Link v3 header starts at file offset 0x20000 and has HWID
0x08400004, HWREV 0x1 and HWREVADD 0x4. The stock flash dumps identify
the same HWID and HWREVADD but have HWREV 0x283. This establishes
the observed image fields. It does not establish loader acceptance
across revisions or the exact erase window.

### Calibration interface in the pinned Builder driver

The existing MT7628 Builder driver uses Factory-relative addressing.
Its pinned EEPROM code reads 0x400 bytes at the adapter's flash offset,
and its Linux flash helper resolves that offset within the named
`Factory` partition. To match the WR840N v4 OEM absolute read at
`0x7f0000`, a board mapping using that helper must resolve to offset zero
inside a `Factory` partition starting at `0x7f0000`. Verify the effective
adapter offset and keep the partition read-only. This address comparison
does not establish that the pinned driver is the source of the OEM module.

[EEPROM source](https://api.github.com/repos/Plumbum-13/padavan-4.4-tplink/git/blobs/f97972a779eb9967a66cb2ebd5535399c0d88d7c)
· [Linux flash helper, pinned blob](https://api.github.com/repos/Plumbum-13/padavan-4.4-tplink/git/blobs/48db28e16ad8c877acd6f3b211fa0bc481e90e38)

## Historical first-install references

[4PDA post 914](https://4pda.to/forum/index.php?showtopic=786959&st=900)
reports a historical first-install transition via stock TFTP Recovery.
The supplied transitional WR841N(RU) v13 image has HWID 0x08410013 and
includes U-Boot. It is evidence of the reported procedure for that
specific image. The retail WR840N v4 port uses its own hardware ID,
flash layout and stock recovery wrapper. The Linaro loader and TRX
remain a separate path with their own validation requirements.

The [2025 Padavan build](https://4pda.to/forum/index.php?showtopic=786959&view=findpost&p=139469530)
is a separate format reference. The inspected ZIP contains a build config
and one 6,160,388-byte TP-Link v3 image with HWID 0x08400004, HWREV 0x1,
HWREVADD 0x4, a header-declared firmware window of 0x7a0000 bytes and
SquashFS at file offset 0x0f3b00. The bootloader fields are zero.
The kernel occupies file offsets `[0x200, 0x0f3b00)`, and the declared
SquashFS extent is `[0x0f3b00, 0x5d1fe8)`. The SquashFS superblock
reports exactly the declared length of `0x4de4e8` bytes. The last
`0xdf1c` bytes after SquashFS contain 0xff padding and two
`de ad c0 de` markers. Those bytes are part of the inspected file,
so the full file size is `0x5e0004`. Its margin to the header limit
is `0x1bfffc` bytes. This is a property of the 2025 sample.
A Linux 4.4.302 image must be measured independently against the
firmware window and any reserved Padavan Storage region.
The image SHA-256 is
`3da177b379e7a7702f186b929387b41ee0ed8079b005af60d7cade57b460e318`.
Its header starts at file offset zero. Renaming it to a recovery filename
would leave the header and the beginning of the kernel in the prefix
skipped by the documented retail stock loader. For a new 4.4.302 image,
validate the exact board and loader revision, wrapper layout, protected
flash regions and recovery path before distributing installation files.



## WR840N v4 radio-driver and calibration requirement

The [2018 4PDA post #1592](https://4pda.to/forum/index.php?showtopic=786959&st=1580)
by `kolosok_ev` explicitly says that, after a settings reset, the community
firmware loads the router's **own radio calibration from its original
`factory` data**. The author also describes one-shot selectable alternatives
(`set_factory_my` and `set_factory_default`) for cases where the factory
calibration is damaged or the firmware was updated without resetting settings.
Those alternative modes explain the historical community image; they are not
the target behavior for this Builder port.

**Builder requirement: use only the calibration stored in the same physical
router's protected OEM factory/radio flash region.** Never embed another
device's EEPROM/calibration, and never silently substitute a donor or bundled
default. If local calibration is missing, malformed or unreadable, fail
visibly and safely. Firmware updates must not erase or rewrite Factory/EEPROM.

The post also identifies a proprietary MediaTek Wi-Fi driver. That statement
does not establish that the community module is byte-identical to the TP-Link
retail module. Extract and compare the WR840N v4 module and its calibration
selection logic against the OEM 170407 module before drawing a provenance
conclusion.

**Porting constraint:** the WR840N v4 Builder Wi-Fi implementation must use
the verified TP-Link/OEM driver lineage only. Do not substitute `mt76`, a
generic MTK fork, or the kolosok_ev community driver as a production driver.
The stock OEM `mt_wifi.ko` has Linux 2.6.36 vermagic and is not a drop-in
module for Linux 4.4.302; adapt the matching OEM driver lineage and build it
for the target kernel ABI. The work is performed in the internal Builder
workflow. Keep the resulting firmware local and do not distribute images
containing these proprietary/vendor components.

Implementation task and acceptance checklist:
[Issue #257 — OEM Wi-Fi driver and per-device factory calibration](https://github.com/Andrzej1973/padavan-classic-builder/issues/257).

## 2018 community OpenWrt builds (kolosok_ev)

The [4PDA post #1592 by kolosok_ev](https://4pda.to/forum/index.php?showtopic=786959&st=1580)
(2018-07-21) describes community OpenWrt builds for **TL-WR840N v4** and
**TL-WR841N v13** using a proprietary MediaTek Wi-Fi driver. The attached
[original `mtk_openwrt.zip`](https://4pda.to/forum/dl/post/13396472/mtk_openwrt.zip)
is 18,734,648 bytes; SHA-256 of the user-supplied copy:
`623369c1a56a1f830f7aae4f60f65f44457ab1295157c65ffdb23adc4183d3cf`.
The ZIP CRC test passed. The archive contains four images:

| Target | Image | Size | SHA-256 |
| --- | --- | ---: | --- |
| TL-WR840N v4 | `sysupgrade` | 4,718,767 | `a3af1a072eb9d861a3b42b794f0b384bcad153ca1e6d36d4c37d66c443f4f91b` |
| TL-WR840N v4 | `tftp-recovery` | 8,126,464 | `ba721ff951ef6bd5df2c9b88f5a5514b0d3f3a72b66c1517c026a96fdba3e540` |
| TL-WR841N v13 | `sysupgrade` | 4,718,768 | `3a67d0f566ddd7e43561d3d7bcb074aebdac4b155dd077a7be1081048064c31f` |
| TL-WR841N v13 | `tftp-recovery` | 8,126,464 | `752a2b9cd9ccfb64abe5a9571d664eef434dc69d2f90bb9daf8a627920896e23` |

The sysupgrade headers identify OpenWrt SNAPSHOT `r7490-888a15f` and the
respective supported-device IDs. In post #1592 the author says the builds use
a proprietary Wi-Fi driver, can select calibration from the unit's own
`factory` partition after resetting settings, and include USB support for
routers that have been physically modified to add USB.

**Repository status:** the exact ZIP is committed at
`.internal/firmware/reference/router-archives/WR840N-reference-materials/mtk_openwrt.zip`.
Its size is 18,734,648 bytes and its SHA-256 is recorded above. The archive
remains a historical community reference, not a Builder image or proof of
hardware acceptance. Do not flash an image for the other model or replace a
unit's own Factory/EEPROM calibration; preserve a full backup and verify
hardware revision, flash layout and recovery path first.


### Community module inspection

For the TL-WR840N v4 sysupgrade image above, the first SquashFS
superblock starts at byte 1549448 (`0x17a488`). Extract the WR840N v4
sysupgrade member with `unzip -p`, then use
`unsquashfs -o 1549448 -cat IMAGE lib/modules/4.14.54/mt7628.ko`
to recover the module for hashing and ELF inspection.

The image contains `lib/modules/4.14.54/mt7628.ko`, an ELF32
little-endian MIPS relocatable object with SHA-256
`251cfa8ff0dc0c50bb94198977c7f95a551414e7e67796395ad73d34f2691501`.
The opkg record identifies package `mt7628`, version 1, and source
path `feeds/mtk/drivers/mt7628`. The module has an
`rtmp_eeprom_of_platform` symbol name in its strings. Its inspected
`.modinfo` contains parameter types and an empty dependency field.
The image includes `lib/firmware/mt7628.eeprom_my.bin`.
These observations identify the community payload and distinguish
its packaging from the retail Linux 2.6.36 `mt_wifi.ko`. They do not
establish source equivalence, the EEPROM selection call path or when
the bundled file is used. Those require separate evidence.

The archived SquashFS registers both one-shot scripts through
`etc/rc.d`. The filenames use the spelling `facrory`:

| Boot order | Script | Input and effect |
| --- | --- | --- |
| S40 | `set_facrory_my` | Copies the bundled `mt7628.eeprom_my.bin` to `/lib/firmware/mt7628.eeprom.bin`. |
| S45 | `set_facrory_default` | Reads `/dev/mtd6`, takes 512 bytes at relative offset `0x20000` and replaces the same firmware file. |

Both scripts remove their own startup link and cycle `ra0`. Neither
script writes to MTD. On a boot where both links are present, S45 runs
after S40. The scripts do not check the read result or validate the
calibration bytes before replacing the file. The hardcoded MTD
index and relative offset describe this OpenWrt image only. They
require an independent partition mapping before comparison with the
retail absolute EEPROM offset. The Builder must exclude both scripts
and the bundled calibration.

The appended DTB from the same sysupgrade image identifies itself as
`TP-Link TL-WR840N v4`. Decode the LZMA-Alone kernel at image offset
`0x200` and extract the FDT at decoded offset `0x410`, using its
header totalsize. The DTB SHA-256 is
`4881b3d1cd1c14677f54c20ff5a15bc69f3948f2b1d38a548fb62c3eaa73e990`.

| DT partition | SPI range (end exclusive) | DT access |
| --- | --- | --- |
| boot | `[0x0, 0x20000)` | read-only |
| firmware | `[0x20000, 0x7c0000)` | writable |
| config | `[0x7c0000, 0x7d0000)` | read-only |
| factory | `[0x7d0000, 0x800000)` | read-only |

The WMAC node declares `mediatek,mtd-eeprom = <0x12 0x20000>`.
Applying that relative offset to the declared Factory base gives
`0x7f0000`, consistent with the retail OEM evidence. This verifies
the address arithmetic for the historical layout. The community
script copies `0x200` bytes, while the retail evidence specifies
`0x400`. Preserve the retail window in the Builder contract.
The DTB does not prove runtime numbering of `/dev/mtd6`.

Phandle `0x12` resolves to the read-only Factory partition shown above.
The window `[0x7f0000, 0x7f0400)` fits inside that partition.
The WR840N v4 recovery member from the same ZIP is exactly `0x7c0000`
bytes. Its entire `0x20000`-byte prefix is zero, and the TP-Link v3
header at file offset `0x20000` identifies hardware `0x08400004`.
Under the documented stock loader skip-and-copy contract, the remaining
`0x7a0000` bytes occupy `[0x20000, 0x7c0000)` in SPI. This leaves
both Config and Factory outside the copy interval. Runtime erase and
write behavior of a Builder candidate remains to be validated.

### Direct comparison with the retail 170407 module

The stock update itself contains the same `mt_wifi.ko` previously
identified in the retail dump. Extract it with `unsquashfs -o 1442304
-cat IMAGE lib/modules/kmdir/kernel/drivers/net/wireless/mt_wifi_ap/mt_wifi.ko`.
Its SHA-256 matches the dump module. Use `readelf -sW` to resolve
each firmware symbol's section, value and size, then hash the ELF
bytes at the section file offset plus the symbol value.

| Module | MCU object | Bytes | Embedded build timestamp | SHA-256 |
| --- | --- | ---: | --- | --- |
| Community | `MT7628_e2_FirmwareImage` | 63888 | `20151201183641` | `09d62db432e6ed9b6a5ce295c7a279df4020f9e88120c62728dafc56ed7770b6` |
| Community | `MT7628_FirmwareImage` | 61920 | `20141110094707` | `5a98fa66fd772cd260cc9ac8d170feaa372c3b8ed43c1c2241e99c61b3b73636` |
| Retail OEM | Both objects | 64560 each | `20161213152835` | `886131e7d8f3e1d575343ca1db1885ecc8dd6e9738472d2a83614a3930bdb82d` |

The community `rtmp_eeprom_of_platform` is an 8-byte MIPS return
stub (`jr $ra` followed by `nop`). In the OEM module the corresponding
function occupies 172 bytes. The stub means the historical DT property's
presence alone does not demonstrate a calibration read through that
function. The community E2 timestamp and size agree with the older
fastcoding reference, but neither establishes that reference's complete
source lineage. The different MCU object hashes and platform-helper bodies
exclude the community module as a match for the retail build.

### Public OEM GPL archive comparison

The SHA-256-verified TP-Link v4 GPL archive declares `rt2860v2_ap.o`
as the Kbuild target under `CONFIG_RT2860V2_AP`. The shipped RU 170407
rootfs instead contains `mt_wifi_ap/mt_wifi.ko`. The archive contains
no entries named `mt_wifi` or `mt_wifi_ap`. The module target and
archive contents do not establish that the published tree builds the
shipped object.

The archive also contains a 512-byte reference EEPROM,
`MT7628_AP_2T2R-4L_V15.BIN`, with SHA-256
`2d55257a64dfc542164b2359e5a6db09abcd711eb92385c8839709c48f2bd8ea`.
This differs from the 512-byte OEM rootfs EEPROM hash above. It is
neither the running unit's calibration nor the 64,560-byte MCU
firmware embedded in the OEM module. Keep it out of the Builder
calibration path.

### OEM U-Boot SPI command coverage

The archived OEM `drivers/spi_flash.c` implements `erase linux`
separately from the arbitrary-range erase and copy commands. Adjusting
`CFG_CONFIG_SIZE` and `CFG_FACTORY_SIZE` protects the computed end
for `erase linux`, but does not constrain those other commands.
The `cp.linux` branch calls `raspi_write` directly, bypassing the
length check in `raspi_erase_write`. In addition, the latter checks
the payload length without checking its destination against the
firmware interval, and its partial-block path erases and rewrites
a full sector.

A project-built loader needs to enforce the WR840N v4 firmware
interval on the actual erase and program operations used by recovery.
Check the whole sector range for a partial-block operation, and
validate the destination independently of the payload length.
Factory, Config and Bootloader should remain protected from
firmware recovery even if a command accepts a different destination.
These findings describe the pinned GPL source. The stock binary's
encoded recovery sequence is separate evidence.

### Historical Ethernet switch roles

The WR840N v4 sysupgrade rootfs in `mtk_openwrt.zip` contains an
`etc/board.d/02_network` rule for `tl-wr840n-v4`. Its userspace
switch configuration assigns logical port 0 to WAN, ports 1–4 to
LAN and port 6 to the CPU link on `eth0`. The LAN entries carry
no individual jack indices. The DTB's `llllw` string is historical
driver input. Use the userspace rule as evidence of the final logical
WAN/LAN roles rather than interpreting the string as socket order.

The logical role assignment is a candidate for the Builder switch
configuration. Individual LAN1–LAN4 labels and cable detection still
require an independent check before enabling board-specific socket
reporting.

### TP-Link v3 header comparison

Reading the big-endian v3 fields directly from the archived binaries
gives the following values. The offset columns show the raw fields in each header.

| Header | HWREV | Declared length | Kernel offset | Rootfs offset | Bootloader length |
| --- | ---: | ---: | ---: | ---: | ---: |
| OEM 170407 updater, outer | `0x283` | `0x7c0200` | `0x20400` | `0x140000` | `0x18224` |
| OEM 170407 updater, inner at `0x20200` | `0x283` | `0x7a0000` | `0x200` | `0x140000` | `0x0` |
| Historical OpenWrt TFTP payload at `0x20000` | `0x1` | `0x7a0000` | `0x200` | `0x17a488` | `0x0` |

All three declare HWID `0x08400004` and HWREVADD `0x4`.
The historical recovery and Prometheus share HWREV `0x1`, while
both OEM header layers use `0x283`. The difference is therefore
between the published image recipes, rather than a consequence of
choosing the outer versus inner OEM header. Loader acceptance of a
new candidate still needs independent evidence.

The [follow-up kernel run 53208965877](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/53208965877)
passed at revision `51f3e65539b7c18231ea9a5b88cf9ef665dbd3ad`. It
linked the Romfile MAC reader and confirmed that the effective kernel
configuration excludes the inherited Wi-Fi drivers. The workflow
verified that the compiled read-only DTB is embedded in `vmlinux`
and verified the checksums of the kernel build outputs. The run did
not boot a router or exercise Ethernet at runtime.

### OEM loader configuration coupling

In the pinned U-Boot source, the ordinary `rt2880.h` branch adds
`CFG_CONFIG_SIZE` and `CFG_FACTORY_SIZE` to `CFG_KERN_ADDR`.
The `ENV_IS_EMBEDDED` branch instead starts the kernel immediately
after the bootloader, and sets `CFG_ENV_SIZE` to zero. A WR840N v4
candidate must prove its effective kernel start and environment
behavior in addition to reserving the protected tail. Setting the
two sizes alone can change the kernel address in the ordinary branch.

The generic TFTP-to-flash menu branch in `lib_mips/board.c` is
compiled out with `#if 0`. It cannot establish the behavior of the
retail reset-triggered recovery command. Optional serial and USB
upgrade branches have separate SPI calls. Any project-built loader
must verify the actual enabled call paths for its own configuration.

The archived `WR840NV4_config` and `WR840NV4_autoconf_h` select
SPI, a 512-Mbit DRAM component on a 16-bit bus, and
`TEXT_BASE=0xBC000000`. Their SHA-256 values are
`b673e405c5c4f735b28235f6b1ac7b7a6ce3e5230697a8578c53f4f17f64cc4d`
and `fc61dd520a64421ffaa08a6fa6ef8dbe6ebc3db2e77da3d7a0056446db654e79`,
respectively. `config.mk` selects `CFG_ENV_IS_IN_SPI` for that
configuration. In `common/env_spi.c`, the non-embedded `saveenv`
erases and rewrites SPI at the computed environment address. That
address is immediately after the loader in the inspected header.
The replacement-loader design must keep environment writes away
from the firmware header and protected stock partitions. Confirm the
compiled environment mode separately from the SPI device selection.

### Local OEM loader compile baseline

Building the hash-verified OEM U-Boot subtree with `WR840NV4_config`
as `.config` and `WR840NV4_autoconf_h` as `autoconf.h` reached the
linker with the Builder SSP MIPS compiler. The first link failed on
multiple definitions from legacy `extern inline` headers. A clean
retry with `-fgnu89-inline` appended to target CFLAGS, as in the
existing K2P U-Boot recipe, linked the `u-boot` ELF. The ELF is
little-endian MIPS32 with entry point `0xbc000000` and SHA-256
`9581e013286af0aed84ebd3f0686ff9ccedb065f65e2e818a02400a2fc356076`.
This is a local compile baseline with the original flash policy.
It provides no evidence of safe erase, write, or hardware boot.

### Local SPI protection prototype and recovery call path

The OEM MT7628 make rules select `drivers/spi_rt6855A_flash.c`.
The local prototype put the range checks into that driver and verified
their presence in the linked MIPS ELF (SHA-256
`bc9a7e38b4a7a1b25522aa3567c30ad1c85a7283314790e512c6a2bad1fde35b`).
The host test of the range function accepted the full firmware window
and its last byte. It rejected writes before or across the window,
inside Config or Factory, and nonpositive or overflowing lengths.

The pinned source declares an embedded environment for SPI in
`include/environment.h`. Its Reset-triggered recovery path in
`lib_mips/board.c` chains TFTP, erase and copy in one command string.
The transfer, image bounds and header must be validated before any
erase or program operation, and each operation result must be checked
before proceeding. The compiled SPI range checks alone do not verify
these recovery prerequisites.

The local follow-up prototype separates the WR840N Reset recovery
download from SPI programming. It rejects a failed or interrupted
transfer, an unexpected length, a wrong TP-Link v3 version or board
ID, and a header with bootloader fields. The guarded SPI operation
must succeed before the reboot command is reached. The local binary
built with the SSP compiler is 91,472 bytes within the 131,072-byte
bootloader partition. Its SHA-256 is
`f55b7ec4797a211ffb51917cbf78cdbf744e6839abbd4ac72fc1eacfad9a43eb`.
The binary, modified sources and build logs are local-only. This
evidence covers compilation and size. It does not cover content
integrity validation or recovery execution on a physical router.

The subsequent local prototype checks the complete TP-Link v3
payload before entering SPI recovery. It uses the public-domain
MD5 implementation preserved in U-Boot revision
[`a59e27997637a2395ae2cc7f809127f24119a167`](https://github.com/u-boot/u-boot/tree/a59e27997637a2395ae2cc7f809127f24119a167).
The upstream `lib/md5.c` and `include/u-boot/md5.h` SHA-256 values
are `d16f6403e6797795149ab75b6ac12c8ffa743aeab0870ef640acc7146b2545ca`
and `02152b6e2908644bdf7baecb7a486895e321e7402a01e67e5c4a6d1396604170`.
A host build of the same checksum implementation matched the
historical recovery checksum and rejected a one-byte modification.
The target ELF links the checksum function and yields a 95,748-byte
local `uboot.bin` with SHA-256
`0216dde7311f644f3912544715fe05c1d031503a78f27b815b7b254c878b3bd6`.
This is a payload corruption check. Recovery execution and post-write
verification are still pending on the target.

The local follow-up adds SPI readback before reset. After a successful
program operation, the loader reads the firmware window in 512-byte
blocks and compares each block against the received payload. A short
read or byte mismatch reports the SPI offset and skips reset.
The SSP build produces a 95,908-byte `uboot.bin` with SHA-256
`e57f3fec9034e31ce2f2f75d87119dc1466b06fc4abfcb875e41485115e1a58e`.
The linked build contains the readback failure path. A host test of the
same loop with mocked SPI accepted the full matching payload, rejected
a changed byte in the last block and rejected a short read at the
reported SPI offset. Its behavior on real SPI hardware is still
unverified.

The OEM kernel's wireless Makefile explicitly has separate build
paths. `CONFIG_RT2860V2_AP` selects `rt2860v2_ap/`, while
`CONFIG_MT_AP_SUPPORT` selects `mt_wifi_ap/`. The latter directory
is absent from the pinned GPL archive. The board-level
`INCLUDE_WLAN_MTK_AC=y` setting adds a build preprocessor flag in
`build/Makefile`; the flag alone does not provide the missing
kernel driver tree. This narrows the source request to the
`mt_wifi_ap` implementation, its effective kernel configuration,
and its matching MCU firmware for RU 170407.

### OEM Wi-Fi startup and Ethernet module dependency

The RU 170407 rootfs `etc/init.d/rcS` loads `rt_rdm.ko` and
`raeth.ko`, runs `config-mii.sh`, then starts `cos`. This script
does not directly load `mt_wifi.ko`. Its Wi-Fi profile and
regulatory data include `etc/RT2860AP.dat` and `etc/SingleSKU_CE.dat`.
The same v4 image contains the Wi-Fi insertion command and the
`oal_wlan_ra_loadDriver` identifier in `lib/libcmm.so` (SHA-256
`572ff0029228095ae228af5af30a6a5f76deafab1764bd716ea6a951b238f46b`).
A [separate v5 UART log](https://gist.github.com/robimarko/fee92c5f5b452bc77c909630431a2dbd)
shows that function issuing the command at runtime on v5. This
identifies the userspace library to trace for v4. The v4 call order
and timing remain unverified.

The extracted OEM `raeth.ko` is 49,140 bytes with SHA-256
`06fbd8b94fb985f62131b370287f800d9a0f39014c181002e26605a5e540c4f9`.
Comparing `mt_wifi.ko` undefined symbols against the Ethernet
module's `__ksymtab_strings` shows one direct import from that
module, `procRegDir`. This identifies the procfs dependency behind
the declared `raeth` dependency. The 4.4.302 port needs to resolve
its ownership and lifetime with the Builder Ethernet stack.
The separate OEM MTD imports require independent Factory safety
review.

The relocation in OEM `raeth.ko:debug_proc_init` resolves the
directory passed to `proc_mkdir` to `mt7628`, with a null parent
(`/proc/mt7628`). The stock Wi-Fi `wl_proc_init` only creates a
directory when the imported pointer is null. Its own relocation
resolves to `rt2880` (`/proc/rt2880`), and the function stores the
result in the same imported pointer. Thus the original driver can
reuse the Ethernet-created directory, but its fallback uses a
different name. A 4.4.302 adaptation must explicitly own its
procfs nodes or use an intentional shared provider with defined
initialization and teardown order. Neither directory name proves
that the radio has initialized.

### Comparison with the Builder's pinned MT7628 driver

The stock RU 170407 module contains the AP driver version string
`4.1.0.0`. The two MT7628 MCU arrays in the lock-pinned
[Plumbum-13 donor](https://github.com/Plumbum-13/padavan-4.4-tplink/tree/d2e524049fa4c41f5c445d17eefc1d27ce65c6a1/trunk/linux-4.4.x/drivers/net/wireless/mediatek/mt7628/embedded/include/mcu)
were decoded from their C initializers. The E2 array is 63,888 bytes
and the other array is 61,920 bytes. Both SHA-256 values match the
corresponding community OpenWrt objects in the table above.
Neither matches the 64,560-byte OEM RU 170407 object.
The shared AP version string is a lineage lead. It does not identify
the exact OEM source revision or justify substituting the donor.

### OEM RF configuration files

The 170407 rootfs ships `etc/RT2860AP.dat` (SHA-256
`115174971d8ae5d55ac9f96a09f2327dc83347bfa0d2004103c6fa481c214c01`)
and `etc/SingleSKU_CE.dat` (SHA-256
`6175ff9d3e0ba89765c683ad3be8dbf52da59a01456de66c5f8b4e17b3dadacf`).
The archived AP profile has an empty CountryCode and Channel 64,
which is outside this board's 2.4 GHz band. This file therefore
cannot establish the effective country, channel or transmit limits.
For hardware acceptance, verify the runtime channel plan, regulatory
limits and factory calibration together before enabling the radio.

The embedded OEM assertion messages identify 38 distinct normalized C
source paths under the inspected `mt_wifi` layout. All 38 paths are
present in the Builder donor's pinned Git tree
`f16a2bbf38ce52544b6535b417c50f7c4e820f58`. The match is for paths
visible in assertion strings. Together with the AP version string it
supports a common source family. The differing MCU payloads and
the absence of matching OEM source prevent an exact revision match.

### Inventory of the OEM GPL archive

The two supplied TP-Link GPL archive copies have the same SHA-256 as
the pinned archive. The archive listing contains no entries under
`mt_wifi_ap/`. It contains six files under `rt2860v2_ap/`, none ending
in `.c`, and 164 C files under `rt2860v2/`. No ZIP or compressed tar
archive was found under the kernel wireless directory. The `rt2860v2/`
source still needs a source-to-binary match before it can be used as
the basis for the retail 170407 driver.

The [Archer C50 v3 GPL mirror at `c15cdaba`](https://github.com/teslamint/GPL_ArcherC50v3/tree/c15cdaba9a32b0677a1d24af055ff369dfda9270/mtk_ApSoC_4320/linux-2.6.36.x/drivers/net/wireless/mt_wifi_ap)
provides a separate comparison point. Its complete Git tree lists only two
Kconfig files and two Makefiles under `mt_wifi_ap/`. No C source appears
in that directory, and no path in the tree names WR840N. These files
show how the SDK refers to the AP driver. They do not establish the
source revision for the WR840N v4 retail 170407 module.

The same SDK's [`build/Makefile`](https://github.com/teslamint/GPL_ArcherC50v3/blob/c15cdaba9a32b0677a1d24af055ff369dfda9270/build/Makefile#L278-L305)
sets `MT7628_DIR` to `drivers/net/wireless/mt_wifi` for Linux 2.6.36.
Its [packaging rule](https://github.com/teslamint/GPL_ArcherC50v3/blob/c15cdaba9a32b0677a1d24af055ff369dfda9270/build/Makefile#L1450-L1453)
names `WR840NV4` alongside `C50V3` and copies radio assets from that directory.
The [GPL export recipe removes](https://github.com/teslamint/GPL_ArcherC50v3/blob/c15cdaba9a32b0677a1d24af055ff369dfda9270/build/Makefile#L2974-L2986)
both `mt_wifi` and `mt_wifi_ap` from its export staging tree. This
identifies the expected source path and explains why an export from
this recipe cannot establish a source match to the retail 170407 module.
The packaged EEPROM file is historical evidence only. The port must
read calibration from the physical unit's own protected Factory data.

### Automated write-boundary check

[`check-wr840n-v4-write-boundaries.py`](../tools/mt7628/check-wr840n-v4-write-boundaries.py)
runs in the board catalogue workflow. It reads the recovery command from
the hash-verified stock loader and runs its erase and copy on a model of
the 8 MiB flash, with the partitions of the probe DTS. Every byte of
Bootloader, Config, Romfile, Rom and Factory has to stay the same,
including the MAC at `0x7df100` and the calibration window
`[0x7f0000, 0x7f0400)`. The inputs are the historical recovery file and
the file that the shared Builder packager writes for the largest candidate
image (`0x760000` bytes, zero-filled prefix).

The check has to refuse, each for its own reason: a writable Factory or an
enlarged firmware partition, a recipe that reaches Config, an erase length
that rounds up into Config, a cut recovery file, and a web update renamed
to `tp_recovery.bin`. It also refuses the recovery commands of the archived
v4 16 MiB, v5 8 MiB and v5 16 MiB loaders on this flash map.

Two properties of the stock recovery matter for packaging. Its `cp.b` has a
fixed length of `0x7a0000` bytes, so a recovery file must have exactly
`0x7c0000` bytes: behind a shorter file the loader would program whatever
the RAM holds. It also clears the proposed Padavan Storage area.

This is a model of the encoded addresses. It does not execute the loader
and does not replace a test on a router.

### Invalid-calibration path of the pinned driver

The pinned MT7628 donor driver, the one that the Builder compiles for other
MT7628 boards, does not meet the calibration requirement of this port:

- `rtmp_ee_flash_init` answers an EEPROM without the chip ID `0x7628` with
  the file `/etc_ro/Wireless/MT7628_EEPROM.bin` or a calibration built into
  the driver, randomizes one byte of the MAC and calls the flash write.
- `rtmp_nv_init` ignores a failed flash read, which then takes the same path.
- `NICReadEEPROMParameters` ignores the result of the EEPROM initialization,
  and its caller ignores the result of that function. Returning an error
  from the EEPROM code alone would not keep the radio off.
- Private driver commands can also load the default calibration or write
  the EEPROM buffer to flash.

A read-only Factory partition makes the kernel refuse the write, but the
radio still starts with calibration that is not from this unit. Before this
driver family can serve WR840N v4, all of these paths have to fail visibly.

A local-only change does so in `ee_flash.c`, `eeprom.c` and
`rtmp_init_inf.c`. In a host test of `ee_flash.c`, the original accepted a
blank, foreign or unreadable Factory with the default calibration and
called the flash write. The changed code refused all three, started with
the unit's own valid calibration and made no write.
The whole changed driver also compiled as a module object for Linux 4.4.302
with the Builder's MIPS toolchain. `ee_flash.o` no longer refers to a flash
write function, and the effective `CONFIG_RT_FIRST_IF_RF_OFFSET` is `0x0`,
which is `0x7f0000` with the Factory partition of the probe DTS. The final
module link, loading and radio operation were not tested.

The vendor source, the change and the objects stay outside this repository.
The link between this donor and the retail 170407 module is still open, so
this does not select the production driver.

### OEM wired PHY initialization

The 170407 rootfs script `sbin/config-mii.sh` (SHA-256
`b65603d28a6f12c96cb3dc7360f29f580e6cb09987377b1579ec4d1a64a91bcd`)
is called by `rcS`. It changes the MII Basic Mode Control Register
of PHYs 0 through 4, first applying `0x3900` and then `0x3300`.
The sequence isolates those PHYs and then clears isolation and
restarts auto-negotiation. It does not configure VLAN membership
or identify the labels of the individual sockets. The first
wired runtime test should verify carrier and negotiation on all
five sockets before using those observations to validate the
logical WAN/LAN map.
