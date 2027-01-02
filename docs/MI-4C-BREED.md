# Xiaomi Mi Router 4C (R4CM) — stock images and Breed research

**Use the stock Xiaomi bootloader for the current Padavan Classic Standard
and SQM images. There is no Breed installation image for R4CM.** The current
images use the stock layout with firmware at `0x160000`.

| Reference | Identity and intended use |
| --- | --- |
| `xiaomi_4c_breed_en.bin` | Despite its filename, the embedded About page identifies an R4AC (Mi Router 4A) Keenetic repack dated 2020-10-07. Archived for identification only. Do not install on R4CM. The internal label does not validate installation on any 4A revision. |
| `breed-mt7688-reset38.bin` | Generic upstream Breed and a historical 4C reference in irisvn's project. The current R4CM bootloader and firmware combination has not been validated. |
| `breed-mt7628-hiwifi-hc5661a*.bin` | HiWiFi HC5661A reference files. |
| English Breed manual | General documentation for the interface. |

The rest of this page records research and prerequisites. Hardware acceptance
of the stock images and of any Breed combination is still pending.

## R1338 candidate for issue #178

The archived Chinese `breed-mt7628-hiwifi-hc5661a.bin` contains the version
string `Version 1.1 (r1338)`. It is 90,078 bytes and its SHA-256 matches
the repository manifest. The same filename currently served by the
[official Breed catalogue](https://breed.hackpascal.net/) identifies itself
as r1337, is 90,055 bytes, and has SHA-256
`8068a7d0bf8b86beab3ea2c77af8a30774d29f9543d44b25a9245e2359053711`.
Treat these as separate inputs. The official download does not authenticate
the archived r1338 bytes.

The [4PDA report #5869](https://4pda.to/forum/index.php?showtopic=979276&st=5860)
describes the author's test of the English translation on their own Mi Router
4C. The binary extracted from the archived English ZIP has SHA-256
`b4dc2d95d88612229212ce7053db71868443e960949731b580ab442679baf897`.
That report is community evidence for testing the candidate. It supplies
neither this project's hardware acceptance nor the write and erase bounds
for that exact binary.

The read-only DTS candidate now follows the five-region map extracted
from the historical `33fe741` kernel below. It remains a software
validation target. Its layout does not establish the erase behavior of the
loader installed on a particular unit.

### Earlier verified coarse probe artifact

The candidate DTB from [kernel probe run 52531118518](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52531118518)
at revision `aca44623d35a655ee5c5bca4ed3a22f89cc798f2` is 3,751 bytes.
Its SHA-256 matches the run manifest:
`bedf529364fd59e160b9cacf0ff88c57ec54a736fb153e632b97dc9833a0e8e2`.
Reading the compiled tree confirms these three contiguous, read-only regions.

| Region | Start | End (exclusive) |
| --- | --- | --- |
| Reserved prefix | `0x000000` | `0x040000` |
| Factory | `0x040000` | `0x050000` |
| Diagnostic firmware window | `0x050000` | `0x1000000` |

The disabled WMAC node references Factory at offset zero. This confirms
the probe's Device Tree encoding. The actual loader write and erase bounds,
settings reservation, radio calibration on the test unit and an installable
image remain separate deliverables.

## Prerequisites for a future Breed port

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

## Direct installation through Breed using the irisvn route

The [irisvn release](https://github.com/irisvn/Xiaomi-Padavan/releases/tag/v3.4.3.9)
is a historical baseline for the exact loader and firmware pair. Static inspection
of its files identified:

| Release asset | Size | SHA-256 |
| --- | ---: | --- |
| `breed-mt7688-reset38.bin` | 91,141 | `50afe4e830be9fdc79c907e835415c6eb4772cd45bf1b198e3ef8fa4363460e8` |
| `MI-4C_3.4.3.9-099.trx` | 8,526,624 | `04b977b6e9a7f2a1ba54ded24270b26d40dfcbbd974a579764ed12063122d1e6` |

The historical TRX starts with uImage magic `0x27051956`. This identifies
the header family, not the flash offset or the erase window.

The planned first-install route is stock Xiaomi firmware → verified Breed →
our R4CM Breed image. Use the irisvn procedure as historical evidence for
installing its exact loader. Once Breed starts on R4CM, confirm the loader
version, selected flash layout and recovery access. Then use **Breed's
firmware upload** to install the matching Padavan Classic Linux 4.4.302
image directly. Installing the old irisvn TRX in between is optional and
serves only as a control test.

Before documenting this route as usable, verify the actual MTD map, loader
boot and write offsets, erase bounds and Wi-Fi calibration location. Build
a distinct image for that exact layout with explicit settings boundaries,
verify the image format and size, and test a firmware-only update that
preserves the loader and the device's own Factory data. The existing
read-only DTB probe provides starting offsets for investigation. The
current stock-layout Standard and SQM images cannot be used for this route.

The historical Padavan WebUI is a separate upgrade path. Enable it as a
documented route only after checking how its validator accepts the new
container and how its updater resolves the target MTD partition and
write length. The historical instructions use Breed's WebUI.

### Historical 33fe741 Breed image

In [4PDA post #2240](https://4pda.to/forum/index.php?showtopic=979276&st=2220#entry116181518)
Mr_yoshi identifies `MI-4C_3.4.3.9L-101-33fe741.zip` as a Breed build for
Mi Router 4C and links the [Hadzhioglu Padavan tree](https://gitlab.com/hadzhioglu/padavan-ng).
The [follow-up](https://4pda.to/forum/index.php?showtopic=979276&st=3160#entry122052450)
advises saving EEPROM and a full flash backup in Breed before using the image.

Static inspection of the supplied ZIP (SHA-256
`3a8e7a5a42e285790995ec89e663ab160b947c190374669bbd38bcd62a7704d7`)
found just `mi-4c.config` and the 7,394,211-byte TRX. The TRX SHA-256 is
`76de795b8d35d1a4304b4fe99f80347fcd011bd4f7e0c86d39db886838ac3ff4`.
It has uImage magic `0x27051956`, product ID `MI-4C` and valid header
and payload CRCs. The LZMA kernel reports Linux 3.4.113. SquashFS starts at
`0xeed90` **within the TRX**. The build config selects MT7628 and enables
WireGuard, OpenVPN, DNSCrypt, Stubby and DoH.

This provides a concrete historical Breed image for comparing the header
and internal payload layout with the Linux 4.4.302 Builder output. The ZIP
contains no bootloader or flash map, and the internal SquashFS offset does
not identify Breed's SPI flash write address or erase limits.

The decompressed kernel contains a contiguous partition descriptor table at
kernel offset `0x24e800`. The table's virtual name pointers resolve to
the five names below. Its ranges match the preserved Hadzhioglu
`XIAOMI/MI-4C` recipe's `pt_ralink_16m.config`.

| Region | SPI offset | Size |
| --- | --- | --- |
| Bootloader | `0x000000` | `0x030000` |
| Config | `0x030000` | `0x010000` |
| Factory | `0x040000` | `0x010000` |
| Firmware | `0x050000` | `0xf70000` |
| Storage | `0xfc0000` | `0x040000` |

The updated Linux 4.4.302 candidate DTS mirrors the five boundaries and
keeps every region read-only for the probe. The `0xf70000` limit
reserves Storage explicitly. The source of that limit is the historical
firmware table, not a measured Breed erase boundary.

### Independent historical 183f22ed5 Breed image

In [4PDA post #3653](https://4pda.to/forum/index.php?showtopic=979276&st=3640#entry126323486)
wtu-2 reports installing this build through Breed on their Mi Router 4C.
The supplied ZIP (SHA-256
`646303c66a73e1007ca9b1fc5cd07c9a072d208e2ce70b5c6abf49f43bc403ee`)
contains one 6,147,795-byte TRX and no configuration or bootloader.
The TRX SHA-256 is
`381f315889408e24adc5f2ce52259c2541613f1a71253437318ae1868443dde4`.
It has uImage magic `0x27051956`, product ID `MI-4C`, valid header and
payload CRCs, and an LZMA-compressed Linux 3.4.113 kernel. Its internal
SquashFS begins at `0xf06a0`, compared with `0xeed90` in `33fe741`.

The partition descriptors at decompressed kernel offset `0x252f70`
match all five names, offsets and sizes in the `33fe741` table above.
The two samples support the same historical layout despite different
internal payload offsets. Neither establishes the erase behavior of the
Breed revision selected for the new Linux 4.4.302 image.

### Breed WebUI screenshots for the historical image

[4PDA post #3165](https://4pda.to/forum/index.php?showtopic=979276&st=3160#entry122052450)
shows separate EEPROM and full-flash backups before updating the historical
`33fe741` image. The firmware upload screenshots show the firmware file
field, a separate EEPROM field and the selected layout `公版 (0x50000)`
(Reference). The displayed offset matches the Firmware start found in
both historical kernels and used in the Builder candidate. The screenshots
document the historical workflow; they do not measure erase boundaries
or validate the new Linux 4.4.302 firmware on hardware.

### Linux 4.4.302 CI candidate

Run [Recipient board firmware](../.github/workflows/mt7621-recipient-firmware.yml)
with `board=MI-4C` and `r4cm_breed_candidate=true` to build the Standard
and SQM Breed candidates. The mode checks the complete compiled Device Tree
layout and applies the `0xf70000` image limit. The regular stock workflow
continues to use its original Device Tree, limits and packaging.

The workflow uploads a separate ZIP artifact for each profile containing
a `Breed-…-untested.trx`, its configuration, notes and checksums. These
are **NOT TESTED ON HARDWARE**. The build is for software validation and
does not use the stock package or release path.

### First hardware report, 2027-01-02

A 4PDA user wrote both candidates of revision `7ddb3fd7` from Breed 1.1 to a
Mi Router 4C. Neither started; the router came back to Breed. The report does
not name the flash chip, the selected layout or a boot log
([thread](https://4pda.to/forum/index.php?showtopic=979276&st=6220)).

The Standard image was then started in an emulated MT7628 with the archived
Breed r1338 in front of it. The flash was filled with synthetic calibration,
without data of a real router.

| JEDEC ID of the emulated 16 MiB chip | Result |
| --- | --- |
| `ef4018`, W25Q128 | Breed starts the kernel from `0x50000`; the root file system mounts and Classic runs up to the LAN setup |
| `5e4018`, ZB25VQ128, and `0b4018`, XT25F128B | Breed starts the kernel; the kernel prints `unrecognized JEDEC id bytes`, finds no root file system and restarts into Breed |

The image format, the start address and the partition map therefore work with
this Breed. The Linux 4.4 kernel refused chips that it does not list, while
Breed and the Linux 3.4 images accept them. The kernel of the MT7628 boards
now accepts an unlisted chip by the 8 or 16 MiB size in its JEDEC ID.

With this change a locally built kernel mounted the root file system with all
three emulated chips, and still refused a flash that does not answer.

This reproduces the symptom. It does not prove the cause on that router: its
chip is unknown, and the emulation does not cover the radio, the Ethernet
switch or the timing of a real board. The `Flash:` line on the Breed page
names the chip; a serial log would show the exact point of failure.

## Stock layout and Breed probe layout

| Layout | Start of Factory | Start of firmware | Firmware window on 16 MiB SPI NOR |
| --- | ---: | ---: | ---: |
| Stock layout, used by our full image | `0x30000` | `0x160000` | `0xe50000` bytes; the last `0x50000` hold the Padavan settings |
| Alternative Padavan layout, candidate for Breed validation | `0x40000` | `0x50000` | `0xf70000` bytes in the historical image map, with Storage reserved |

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

## Reference links

See the [official Breed catalogue](https://breed.hackpascal.net/) for upstream files. The archive index below preserves the original filenames and checksums for provenance.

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

The Xiaomi-named archive retains its original filename for checksum comparison. Its board identity is established by the embedded page described below.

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

The payload is an LZMA stream at `0x2f04` and unpacks to code linked at
`0x80100000`. Its code and pages were read without running them:

| Question | Answer in this file |
| --- | --- |
| Board | the About page says `Breed for Keenetic on Xiaomi R4AC`, repack of 2020-10-07. R4AC is Mi Router 4A, not 4C (R4CM) |
| Start of firmware | the automatic start tries `0x60000`, `0x50000`, `0x40000` and `0x30000`, in this order |
| Accepted image | the automatic start wants the U-Boot header `0x27051956` that our TRX has, or the header of a WNDR3700 v5 |

The update page is the same in the current upstream
[`breed-mt7688-reset38.bin`](https://breed.hackpascal.net/) r1337 for this SoC
with Reset on GPIO 38 (SHA-256
`51f1c14cca89aeacb3b47c1f7bc1507186e19a6e9904f666da4287ce1740f373`, MD5 as in the
`md5sum.txt` of its site). It offers these layouts; the write range was read
from the r1337 file:

| Layout | EEPROM, 64 KiB | Firmware is written from |
| --- | ---: | ---: |
| Compact | `0x30000` | `0x40000` |
| Reference, preselected (labelled Keenetic in the repack) | `0x40000` | `0x50000` |
| Big | `0x50000` | `0x60000` |
| Phicomm | `0x40000` | `0xa0000` |

Breed erases and writes as many bytes as the uploaded file has, and refuses a
firmware file by size only when it would run past the end of the flash. It reserves
nothing at the end, so the image itself must leave room for settings.

What follows for Xiaomi Mi Router 4C:

- the full image for the stock layout does not work with this Breed. Its
  `0x160000` is neither among the start addresses nor among the layouts;
- the candidate device tree with Factory at `0x40000` and firmware at
  `0x50000` matches the Reference layout. The largest window is `0xfb0000`
  bytes, less the Padavan settings;
- the calibration of the stock flash is at `0x30000`. The Reference layout
  needs a copy at `0x40000`, made from the dump of the same router;
- the supplied file names another model. Memory setup, flash detection and
  Reset of either file on a 4C are not confirmed. This is what blocks a Breed
  image: one tested loader for R4CM is needed first.

Our image is built for the stock layout. It must not be written to `0x50000`:
the built-in device tree reads the calibration at `0x30000` and keeps its
settings at `0xfb0000`.

### Reference files and the Builder package

The [board catalogue](../.internal/firmware/boards/boards.json) selects the
stock R4CM recipe for `mi-4c`. The loader archive directory is preserved
as reference material. It has no matching build or packaging reference in
the workflow, tools, build engine or dependency lock at this revision.
The catalogue download and forum report establish separate provenance
for the compared files. Redistribution terms for the archived loader
variants have not been established by this inspection.

In [bundle run №54](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52954617642),
`MI-4C-Classic-build2-untested.zip` matches the bundle manifest SHA-256
`539a8525209084d4ab55467741801910402a4ab91f5eec75edad057f043a944b`.
Its only image members are the Standard and SQM stock TRX files. There
is no separate loader archive, Breed DTB or Breed firmware image in the ZIP.
Neither TRX contains an exact byte sequence matching the archived loader
binaries or ZIPs. This establishes the reference/package boundary for
that build; it supplies no evidence about Breed's physical write behavior.

## English interface

An English interface is a localization preference. Any future English R4CM loader needs independent hardware and layout verification before it can be documented as an installation option.
