# Xiaomi Mi Router 4C (R4CM) — stock images and Breed research

**The current Padavan Classic Standard and SQM images are for the stock
Xiaomi bootloader only. A community hardware-tested Breed candidate for R4CM
has now been identified, but a separate Linux 4.4.302 Breed image and its
flash layout are not yet validated.** The stock images use firmware offset
`0x160000` and must not be installed through Breed.

| Reference | Identity and intended use |
| --- | --- |
| `xiaomi_4c_breed_en.bin` | Despite its filename, the embedded About page identifies an R4AC (Mi Router 4A) Keenetic repack dated 2020-10-07. Archived for identification only. Do not install on R4CM. The internal label does not validate installation on any 4A revision. |
| `breed-mt7688-reset38.bin` | Generic upstream Breed and a historical 4C reference in irisvn's project. The current R4CM bootloader and firmware combination has not been validated. |
| `breed-mt7628-hiwifi-hc5661a.bin` | Preferred R4CM candidate: Breed 1.1 R1338, listed for Xiaomi Mi Router 4C and reported tested on a physical 4C. See the dedicated candidate section below. Not yet hardware-accepted as part of our Linux 4.4.302 image. |
| `breed-mt7628-hiwifi-hc5661a-En.zip` | English-UI translation of the R1338 candidate; keep as a separate optional reference. |
| `breed-mt7688-reset38.bin` | Generic MT7628 Reset-GPIO38 alternative and historical 4C reference; secondary to the R1338 HC5661A candidate. |
| English Breed manual | General documentation for the interface. |

The rest of this page records research and prerequisites. Physical acceptance
of our stock images is still pending. The loader candidate evidence below
establishes a promising R4CM-compatible Breed binary, not a validated
Padavan Classic Linux 4.4.302 Breed image or installation layout.

## R4CM-specific Breed candidate — agent search notes

**Preferred file:** `breed-mt7628-hiwifi-hc5661a.bin`
- Breed version: **1.1 R1338**, build date **2021-12-16**.
- Size: **90,078 bytes**.
- SHA-256 from the repository manifest:
  `955f59dce7933272453be6ca1a13393c68abf0ff7d04a5bf95618cb9208b47ac`.
- Canonical repository path:
  `.internal/firmware/reference/bootloaders/mi-4c/breed-mt7628-hiwifi-hc5661a.bin`.
- Manifest:
  `.internal/firmware/reference/bootloaders/mi-4c/SHA256SUMS`.
- Git blob SHA recorded for the archived upstream mirror copy:
  `f027c841fc033716938b644962983f8183702736`.
- Breed parameters documented for this build: Reset GPIO#38; serial console 115200 baud.

### Evidence for R4CM compatibility

1. The R1338 mirror catalogue explicitly lists Xiaomi Mi Router **4C** among supported models, alongside Mi Router 3C and 4A:
   [Breed R1338 English catalogue](https://github.com/vodek3/Breed-Bootloader-English-Translation).
2. In [4PDA post #5869](https://4pda.to/forum/index.php?showtopic=979276&st=5860), user `vodek` reports testing `breed-mt7628-hiwifi-hc5661a.bin` on his own Xiaomi Mi Router 4C without problems.
3. In [4PDA post #6200](https://4pda.to/forum/index.php?showtopic=979276&st=6180), the R1338 file is again listed with practical tests including Xiaomi Mi Router 4C.
4. The upstream author download path cited in the discussion is:
   [Breed R1338 — breed-mt7628-hiwifi-hc5661a.bin](https://breed.hackpascal.net/r1338%20%5B21-12-16%5D/breed-mt7628-hiwifi-hc5661a.bin).

This is sufficient to prioritize this exact loader as the R4CM candidate. It is
not proof that our own Linux 4.4.302 firmware image, candidate partition map,
Factory relocation or update procedure is safe. Keep those acceptance items
open until verified against a physical R4CM and its own flash dump.

### English translation

The translated variant is archived separately:
`.internal/firmware/reference/bootloaders/mi-4c/breed-mt7628-hiwifi-hc5661a-En.zip`
SHA-256:
`2eb854dcb240510a673867e5024be636044d304c9803d89c1822a2bf95101cfc`.
The corresponding English translation was reported working on a Chinese
Mi Router 4C in [4PDA post #5897](https://4pda.to/forum/index.php?showtopic=979276&st=5880).
Prefer the original non-translated binary as the primary reference; treat
the English build as a separate optional variant and verify its own bytes
and behavior before use.

### User-provided local search location

The user says the workstation directory containing downloaded bootloaders is:

`C:\Users\ANDRZEJ\Desktop\WR1200JS\цікаві файли`

This is a **machine-local Windows path**, not a path available to GitHub,
CI, Codespaces or a remote coding agent by itself. An agent operating on
that same Windows workstation should search this folder recursively for
`breed-mt7628-hiwifi-hc5661a.bin`, `breed-mt7628-hiwifi-hc5661a-En.zip`,
`breed-mt7688-reset38.bin`, and other files containing `breed`, `mt7628`,
`hc5661a` or `R4CM`. For an agent operating only against the repository,
start with the canonical repository path and manifest above; do not assume
the local Windows directory is mounted.

Suggested PowerShell inventory command on the user's workstation:

```powershell
$root = 'C:\Users\ANDRZEJ\Desktop\WR1200JS\цікаві файли'
Get-ChildItem -LiteralPath $root -Recurse -File |
  Where-Object { $_.Name -match 'breed|mt7628|hc5661a|R4CM' } |
  Select-Object FullName, Length
```

For any matching candidate, calculate SHA-256 and compare it with the
repository manifest before treating it as the same binary. Do not overwrite
the archived file merely because another file has a similar name.

### Important exclusion

Do **not** confuse this candidate with `xiaomi_4c_breed_en.bin`. Its embedded
About page identifies it as an R4AC (Mi Router 4A) Keenetic repack, not a
verified R4CM loader. Do not install it on the 4C.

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

## Stock layout and Breed probe layout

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
- `breed-mt7628-hiwifi-hc5661a.bin` R1338 is now identified as a
  community-tested R4CM loader candidate (see the evidence above). The
  remaining blocker is validation of its exact flash layout and of a
  separate Linux 4.4.302 image on the target hardware.

Our image is built for the stock layout. It must not be written to `0x50000`:
the built-in device tree reads the calibration at `0x30000` and keeps its
settings at `0xfb0000`.

## English interface

An English interface is a localization preference. Any future English R4CM loader needs independent hardware and layout verification before it can be documented as an installation option.
