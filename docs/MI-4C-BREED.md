# Xiaomi Mi Router 4C (R4CM) — preparation for Breed

This guide records the proposed installation route for Padavan Classic on
Linux 4.4.302. The bootloader binaries, flash layout and final image
combination have not been verified on hardware. Stop before writing flash
until the checks below are complete.

## Stock to Breed

1. Confirm the label says Xiaomi Mi Router 4C and verify MT7628AN, 16 MiB
   SPI NOR, board revision, stock firmware version and the live partition
   map. Other Mi Router 4 models require their own procedures.
2. With authorized administrative access, save the full SPI flash and a
   separate copy of the original bootloader, configuration and factory
   calibration. Check dump sizes and SHA-256, keep two private copies, and
   establish a recovery path with a compatible SPI programmer before
   replacing the loader. Never share raw dumps or use another unit's EEPROM.
3. Validate the exact Breed binary for this revision against a trustworthy
   upstream checksum or other provenance, and establish its flash map,
   reset behavior and accepted image format. Replacement of the Bootloader
   region requires a separate maintenance decision after those checks.
4. Once a verified Breed installation is in place, connect a PC by Ethernet
   to a LAN port on an isolated network. The historical procedure holds
   Reset during power-on and opens Breed at `http://192.168.1.1/`.
   Confirm the loader version, detected flash size and selected layout before
   opening the firmware upload page.

The irisvn README documents an older stock-to-Breed sequence using
`breed-mt7688-reset38.bin`, followed by its own TRX. It is historical
evidence for the sequence. Its Linux 3.4 tree and image are outside the
Linux 4.4.302 build inputs. [Historical source](https://github.com/irisvn/Xiaomi-Padavan/blob/a314b98661f34341df54af5f9ac4fa92db1525d3/README.md#how-to-install-padavan-from-stock)

## Flash layout and installing our image

| Layout | Start of Factory | Start of firmware | Firmware window on 16 MiB SPI NOR |
| --- | ---: | ---: | ---: |
| Stock layout, used by our full image | `0x30000` | `0x160000` | `0xe50000` bytes; the last `0x50000` hold the Padavan settings |
| Alternative Padavan layout, candidate for Breed validation | `0x40000` | `0x50000` | At most `0xfb0000` bytes before checking reserved regions |

The alternative offsets are recorded in the existing port notes. The
specific Breed binary's effective layout remains unverified. Confirm its
actual write window and reserved regions, then match the Linux DTS, EEPROM
location, image header, payload offsets and maximum size to that layout.
The kernel probe uses read-only partitions; its outputs cannot be used as
an install image. [Linux 4.4.302 port notes](https://github.com/Andrzej1973/padavan-classic-builder/blob/39f478ab24d4d9e10572f3cbe84931ecee7ec724/docs/MI-4C-PORT.md)

After a matching full image passes those checks, verify the downloaded
artifact against its manifest and SHA-256. In Breed, select the matching
layout and update only the firmware area. Leave the bootloader and
calibration fields untouched. Any required Factory relocation needs a
separate recovery-tested migration using this unit's own data. Verify
serial boot, LAN, MAC addresses, Wi-Fi calibration and recovery access
before marking the procedure usable.

## Downloads

| File | Download |
| --- | --- |
| English Breed manual (ZIP with DOCX) | [Download manual](https://raw.githubusercontent.com/Andrzej1973/padavan-classic-builder/39b6265ab7b045925a4030f227a1e6575f1074ce/reference/bootloaders/mi-4c/Breed%2BManual%2B%5B2022%5D%2BEn.zip) |
| English Breed candidate labeled Xiaomi 4C | [Download ZIP](https://raw.githubusercontent.com/Andrzej1973/padavan-classic-builder/39b6265ab7b045925a4030f227a1e6575f1074ce/reference/bootloaders/mi-4c/xiaomi_4c_breed_en.zip) |
| English Breed labeled HiWiFi HC5661A | [Download ZIP](https://raw.githubusercontent.com/Andrzej1973/padavan-classic-builder/39b6265ab7b045925a4030f227a1e6575f1074ce/reference/bootloaders/mi-4c/breed-mt7628-hiwifi-hc5661a-En.zip) |
| Breed binary labeled HiWiFi HC5661A | [Download BIN](https://raw.githubusercontent.com/Andrzej1973/padavan-classic-builder/39b6265ab7b045925a4030f227a1e6575f1074ce/reference/bootloaders/mi-4c/breed-mt7628-hiwifi-hc5661a.bin) |
| SHA-256 checksums | [Download SHA256SUMS](https://raw.githubusercontent.com/Andrzej1973/padavan-classic-builder/39b6265ab7b045925a4030f227a1e6575f1074ce/reference/bootloaders/mi-4c/SHA256SUMS) |

The manual covers Breed in general. Follow the Xiaomi 4C checks above for
this board. The HiWiFi downloads are reference files for a different model.

## Inventory of supplied files

The [original files and SHA-256 manifest](../.internal/firmware/reference/bootloaders/mi-4c/)
are archived as user-supplied reference material. The checksums identify
the supplied bytes. The archives were inspected without running their
contents. Upstream authenticity and hardware compatibility remain unverified.

| Filename | ZIP member, if applicable | SHA-256 |
| --- | --- | --- |
| `breed-mt7628-hiwifi-hc5661a-En.zip` | `breed-mt7628-hiwifi-hc5661a-En.bin` | `2eb854dcb240510a673867e5024be636044d304c9803d89c1822a2bf95101cfc` |
| `breed-mt7628-hiwifi-hc5661a.bin` | | `955f59dce7933272453be6ca1a13393c68abf0ff7d04a5bf95618cb9208b47ac` |
| `Breed+Manual+[2022]+En.zip` | `Breed Manual [2022] En.docx` | `7790b20b1b8c7cf67def345c17e467cf343483566014350b10b38aa677840549` |
| `xiaomi_4c_breed_en.zip` | `xiaomi_4c_breed_en.bin` | `19317d0230607ef8b4996e2a316da90e9ef4739fa9cd6ea7bda82c7d1e9ad190` |

The HiWiFi files identify another board by name. The Xiaomi-named file is
a candidate for identification. The supplied manual describes generic
Breed behavior. None establishes that its layout matches the irisvn
binary or our Linux 4.4.302 image.

### Static contents of the Xiaomi-named file

`xiaomi_4c_breed_en.bin` from the ZIP was read without running it on
2026-12-29. SHA-256 of the binary:
`e85c4f5908dbe1d49bf24db2686054c20a543dcde4d7ad32d9ce8b2e5e24127b`.

| Range in the file | Contents |
| --- | --- |
| `0x0–0x1634b` | Breed 1.1 r1280, build date 2020-01-14, `git-b25d507`, with a compressed payload |
| `0x1634c–0x2ffeb` | erased (`0xff`) |
| `0x2ffec–0x2ffff` | the mark `ENV` in the last four bytes |

The file is `0x30000` bytes long, so it looks like a copy of the first three
64 KiB blocks of a flash rather than a bare loader. What follows from it:

- the loader itself fits the stock 128 KiB Bootloader partition;
- writing the whole file also overwrites the stock Bootenv partition at
  `0x20000–0x2ffff`, where the `ENV` mark suggests a Breed environment block;
- the file ends where the stock Factory partition starts, so writing exactly
  this file at `0x0` does not reach the calibration at `0x30000`.

The payload is compressed in a form that the static check did not recognise.
Still open: from which address this Breed starts a firmware, which areas its
update page writes, whether it can use the stock layout with firmware at
`0x160000`, which image header it accepts and whether Reset on GPIO 38 opens
it. The HC5661A files are 89 598 and 90 078 bytes long and hold Breed 1.1
r1338 for another board.

Our image is built for the stock layout. It must not be written to `0x50000`:
the built-in device tree reads the calibration at `0x30000` and keeps its
settings at `0xfb0000`.

## Optional English Breed interface

An English-language Breed build may be installed later as a separate
bootloader update. First verify the replacement binary for the exact
Xiaomi Mi Router 4C revision, flash chip, reset behavior and existing
flash layout. Match the bootloader write region and preserve the original
flash and Factory backups. In Breed, use only its bootloader update
option once those checks pass. After reboot, confirm that recovery opens,
the layout is unchanged and the installed firmware still boots.

The English label describes the interface language. Compatibility of the
supplied Xiaomi-named English binary remains unverified. Keep the current
working Breed installation until the replacement is validated.
