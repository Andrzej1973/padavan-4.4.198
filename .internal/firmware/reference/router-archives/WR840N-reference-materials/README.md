# Router reference-materials bundle

This bundle was prepared from the user-supplied `цікаві файли.7z` archive on 2026-12-31.
It is a **reference collection**, not a set of approved images for the Padavan Classic Builder.
Do not flash any image until board revision, flash size, partition map and intended bootloader have been verified.

## Where the files are

Since 2027-01-02 this directory keeps only texts, the catalogue and checksums.
The images, bootloaders, tools and manuals listed below are third-party files
whose redistribution terms were not confirmed, and no build uses them. The
project owner keeps them in a private archive under the same paths.
`SHA256SUMS` identifies every file.

The last commit with the files is `2963ecebfb9ab8efe5be1d82cab88f5a668ea7e7`.
To restore one of them from Git history, run from the repository root:

```sh
git show 2963eceb:PATH > FILE
```

## Contents

### `TP-Link/TL-WR840N-V4/firmware/stock/`
- `TL-WR840Nv4_RU_0.9.1_3.16_up_boot_170407_rel44306.bin` — TP-Link TL-WR840N V4 Russian stock firmware, source name includes `0.9.1_3.16`, build 2017-04-07, release `44306`. Reference/recovery material only; verify exact hardware revision before use.

### `TP-Link/TL-WR840N-V4/firmware/recovery/`
- `tp_recovery.bin` — TP-Link recovery-style image from the supplied ZIP. Static strings show Ralink U-Boot 5.0.0.0 (2022-08-03). This is not the OpenWrt TFTP image listed below; the two binaries have equal length but different SHA-256 values.

### `TP-Link/TL-WR840N-V4/firmware/openwrt/`
- `sysupgrade/openwrt-ramips-mt76x8-tl-wr840n-v4-squashfs-sysupgrade.bin` — OpenWrt sysupgrade image for TL-WR840N V4 / ramips MT76x8.
- `tftp-recovery/openwrt-ramips-mt76x8-tl-wr840n-v4-squashfs-tftp-recovery.bin` — OpenWrt TFTP recovery image for the same target.

### `TP-Link/TL-WR840N-V4/bootloaders/uboot/`
- `v6.2-32ram/` — three supplied U-Boot builds named for 4/8/16 MB flash variants and 32 MB RAM. The original MD5 list is preserved. The archive's filename does not fully identify PCB revision; confirm board compatibility independently.
- `modified-v4-v5/` — modified U-Boot variants for WR840N V4/V5 and named flash sizes, including an original V5 variant. The original MD5 list is preserved. Treat each variant as a separate image; do not infer compatibility from flash size alone.

### `TP-Link/Archer-C20-V4/legacy-images/`
- `Keenetic-City-KN-1510-stable-3.8.7-Breed-r1280-SANITIZED.bin` — 16 MiB legacy Keenetic City image supplied under an Archer C20 V4 filename. Static inspection finds embedded Breed 1.1 r1280 (build 2020-01-14). Its `servicetag`, `sernumb` and `servicepass` fields were replaced with same-length placeholders. This is a modified research copy, not byte-identical to the source; not a current Builder artifact and not hardware-validated.

### `TP-Link/TL-WR840N-V4/tools/keenetic-mesh-service-code-generator/`
- `generator.py` — Python tool that replaces `servicetag`, `sernumb` and `servicepass` fields inside a supplied `.bin` to create distinct service identifiers for a multi-device Keenetic Mesh setup. It writes a new suffixed file alongside the input; it does not overwrite the input file.
- `generateMesh.bat` — Windows drag-and-drop launcher adapted to this reorganized folder layout; it uses the included portable Python runtime.
- `README.txt` — original short usage note (Russian), with trailing whitespace removed.
- `python-runtime/` — portable Python 3.7 runtime extracted from the supplied package; the original package container is not copied because it contains an unredacted sample image.

### `legacy-images/identity-mismatch/`
- `Xiaomi4C_4.1.7-SANITIZED.bin` — filename in the source package suggests Xiaomi 4C, but static strings identify `product=TP-LINK WR840N V.4&5` and embedded Breed 1.1 r1280. Service identifiers were replaced with same-length placeholders. **Identity conflict: do not classify or flash this as a Xiaomi 4C image.** This is a modified research copy only.

### `docs/`
- `Breed-Manual-English-2018-translation.docx` — English translation of a general Breed bootloader manual. It documents general features and supported targets; it is not an installation recipe for every router.
- `Breed-Web-Console-Upgrade-Example.png` — generic screenshot of the Breed Web Console upgrade page supplied alongside the Keenetic generator package. The screenshot shows a sample `mr70x_16mb.bin`; it is not evidence of compatibility with WR840N, Archer C20 V4 or Xiaomi R4CM, and is not a flashing guide.

## Existing duplicate files already in the repository

The supplied `breed-mt7628-hiwifi-hc5661a.bin` and `breed-mt7628-hiwifi-hc5661a-En.zip` are byte-for-byte identical to the already archived files under:
`.internal/firmware/reference/bootloaders/mi-4c/`
Do not create a second copy. The non-translated R1338 loader is the preferred R4CM candidate described in `docs/MI-4C-BREED.md`.

## Excluded from this public reference bundle

- `MI-MINI прошивка.7z` — intentionally excluded at the user's request; old Xiaomi Mi Mini firmware is not needed by this Builder.
- `52607_TP-Link-TL-WR84.zip`, `dump.zip`, `tpl-tl-840v4(dump).zip` — raw/full flash dumps. Static inspection found stored SSIDs, Wi-Fi pre-shared keys/WPS DevicePassword fields and MAC/BSSID values; these are device configuration/calibration data, not generic firmware packages. Keep the originals in a private local archive or sanitize and re-validate before any public release. The attached `v4.txt` also documents extraction of Wi-Fi credentials from the dump.
- Two legacy Keenetic images in the source archive contained populated `servicetag`, `sernumb` and `servicepass` fields. The public research copies in this bundle replace those values with same-length placeholders. The original byte-identical images are intentionally not included.
- `TL-WR840N_V4_GPL.tar.gz` — 226,711,205 bytes compressed (about 216 MiB); the tar contains 52,330 regular files and expands to 709,380,758 bytes (about 677 MiB). Its `README` identifies a TP-Link TL-WR840N V4 GPL source release and documents the `MODEL=WR840NV4` build sequence (Ubuntu 12.04+, GCC 4.6.3+, GNU Make 3.81). The root `COPYING` is GNU GPL version 2, but the archive also bundles mixed third-party components, prebuilt toolchains and an `apps/private` subtree (40 prebuilt vendor binaries, about 2.48 MB). Do not mirror the whole archive in this repository yet: it exceeds GitHub's ordinary 100 MiB per-file limit and needs a component-level license/provenance review. A source-only selection or separately managed release/LFS object can be considered after that review.

## Safety

- These are historical/vendor/community reference files; no binary has been run on a router as part of this cataloguing.
- No file in this bundle is automatically approved for flashing.
- Never write a U-Boot or full flash image based only on filename. First verify board revision, SoC, flash size, RAM, partition map, checksums and recovery path.
- Do not use any raw dump as a donor image for another router. Preserve each device's own MAC, Factory/EEPROM and radio calibration.


## Community OpenWrt reference — 4PDA post #1592 (external source)

- Author: `kolosok_ev`; post date: 2018-07-21.
- [Forum post](https://4pda.to/forum/index.php?showtopic=786959&st=1580) · [original `mtk_openwrt.zip` attachment](https://4pda.to/forum/dl/post/13396472/mtk_openwrt.zip).
- Targets: **TP-Link TL-WR840N v4** and **TP-Link TL-WR841N v13**.
- Contents: one sysupgrade image and one TFTP-recovery image for each target.
- User-supplied archive: 18,734,648 bytes; SHA-256 `623369c1a56a1f830f7aae4f60f65f44457ab1295157c65ffdb23adc4183d3cf`; ZIP CRC validation passed.
- The author describes a proprietary MediaTek Wi-Fi driver, Factory-based calibration selection and USB support for physically modified boards.
- **Path in Git history and the private archive:** `.internal/firmware/reference/router-archives/WR840N-reference-materials/mtk_openwrt.zip` (18,734,648 bytes; SHA-256 above). The file was committed until 2027-01-02 as a reference archive only, not a Builder firmware artifact. See `docs/ROUTER-REFERENCE-INVENTORY.md` for hashes of all four contained images.

Treat this as a historical community reference, not a current Builder artifact.
Verify exact device revision and preserve the device's own Factory/EEPROM data
before considering any recovery or installation use.

## Factory calibration and OEM driver policy

The 4PDA author explicitly states in [post #1592](https://4pda.to/forum/index.php?showtopic=786959&st=1580)
that, after resetting settings, the community image loads the router's own
radio calibration from its original `factory` data. The post also documents
selectable alternative values for recovery from damaged calibration or an
update without reset. These are historical community-image options, not
approved Builder behavior.

For the WR840N v4 Builder port, calibration must come only from the same
device's protected OEM factory/radio flash region. No donor EEPROM, bundled
calibration or silent fallback is allowed. Production Wi-Fi must use the
verified TP-Link/OEM driver lineage only; this bundle's proprietary community
driver is a comparison candidate until it has been checked against the stock
170407 module. See [Issue #257](https://github.com/Andrzej1973/padavan-classic-builder/issues/257).
