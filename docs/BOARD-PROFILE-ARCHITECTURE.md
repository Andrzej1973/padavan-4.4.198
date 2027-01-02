# Board profile architecture

The admission registry is [.internal/firmware/boards/boards.json](../.internal/firmware/boards/boards.json). Package selection in
[board profiles](../.internal/firmware/boards/profiles/) does not by itself supply a board port.
The stable selector [board-catalog.py](../tools/board-catalog.py) delegates
validation to [board_catalog.py](../tools/repository/board_catalog.py).

## Catalog source boundary

Every board in `.internal/firmware/boards/boards.json` uses the same canonical
record shape. Admission and delivery fields (`id`, `name`, `build_enabled`,
`recipe`, `status`, `config`, `bundle`) sit beside the firmware identity
(`product`, `title`, `linux`, `macro`, `profiles`, `platform`). All
physical properties live in one `hardware` object: exact silicon and board
revision, DTS/image model, flash and partition limits, radios, USB/port data,
source provenance and hardware evidence. Development-only boards use the same
product/platform/Linux/hardware layout but are kept outside the build-enabled
`boards` list until admitted.

There is no nested `recipient` record. The historical
`tools/recipient/registry.py` API is now only a computed compatibility
adapter for existing staging and build scripts; it projects canonical fields
at runtime and does not maintain a second description. Builder catalogue
generation and admission validation read the canonical JSON directly.

The names have separate jobs. The root `name` is the public Builder label;
`product` identifies the firmware product; `hardware.model` is the model
string checked against the board DTS and image. For example, Builder ID
`mi-4` is displayed as `Xiaomi Mi Router 4 (R4)`, maps to product `MI-4`,
and retains the image model string `Xiaomi 4`. Builder ID `newifi3` is
displayed as `D-Team Newifi D2` and maps to product `NEWIFI3`.

`platform` selects the shared build/staging family (for example `MT7628`);
`hardware.soc` retains the exact chip designation (for example
`MT7628AN`). This distinction matters for family-level recipes which stage
a related but not identical chip implementation.


## Current Builder admission snapshot — 2026-12-30

| Board | Builder ID | Kernel | Profiles selectable in Builder | Physical/device evidence |
| --- | --- | --- | --- | --- |
| YOUHUA WR1200JS | `wr1200js` | 4.4.302 | Standard, SQM, IoT | Partial: IoT acceptance credited to build #1704; overall runtime scope remains separate. |
| Xiaomi Mi WiFi Mini (R1CM) | `mi-mini` | 4.4.302 | Standard, SQM | Not tested on hardware. |
| Xiaomi Mi Router 4 (R4) | `mi-4` | 4.4.302 | Standard, SQM, IoT | Not tested on hardware. |
| ASUS RT-AC1200GU | `rt-ac1200gu` | 4.4.302 | Standard, SQM, IoT | Not tested on hardware. |
| SNR-CPE-ME1 | `snr-me1` | 4.4.302 | Standard, SQM, IoT | Not tested on hardware. |
| Xiaomi Mi Router 3G v2 | `mi-r3gv2` | 4.4.302 | Standard, SQM, IoT | Not tested on hardware. |
| Xiaomi Mi Router 3G | `mi-r3g` | 4.4.302 | Standard, SQM, IoT | Not tested on hardware. |
| Lenovo Newifi D1 | `newifi` | 4.4.302 | Standard, SQM, IoT | Not tested on hardware. |
| D-Team Newifi D2 | `newifi3` | 4.4.302 | Standard, SQM, IoT | Not tested on hardware. |
| TOTOLINK A3004NS | `a3004ns` | 4.4.302 | Standard, SQM, IoT | Not tested on hardware. |
| Lenovo Newifi Mini (Y1) | `newifi-mini` | 4.4.302 | Standard, SQM | Not tested on hardware. |
| Xiaomi Mi Router 3 (SPI) | `mi-3-spi` | 4.4.302 | Standard, SQM | Not tested on hardware. |
| Xiaomi Mi Router 3 | `mi-3` | 4.4.302 | Standard, SQM | Not tested on hardware. |
| ASUS RT-N56U A1 | `rt-n56u` | 4.4.302 | Standard | Not tested on hardware. |
| ASUS RT-N56U B1 | `rt-n56ub1` | 4.4.302 | Standard, SQM, IoT | Not tested on hardware. |
| Xiaomi Mi Router 4C (R4CM) | `mi-4c` | 4.4.302 | Standard, SQM | Not tested; stock Xiaomi bootloader images only, no Breed image. |
| TP-Link Archer C20 v4 | `archer-c20-v4` | 4.4.302 | Standard, Performance | Previous image/ZIP CI verified; stock TP-Link v4 bootloader only; device not tested. |
| Phicomm K2P (A1/A2) | `k2p` | 4.4.302 | Standard, SQM | Not tested; image only for the stock flash map with firmware at `0xA0000`. |
| ASUS RT-N14U | `rt-n14u` | 4.4.302 | Standard, SQM | Not tested on hardware. |

Every row above maps to a board record with `build_enabled: true` in the canonical registry. This is
Builder admission, not a blanket claim that every image is release-ready or
that each device has passed physical acceptance. The exact board count and
machine-readable support status belong exclusively to `boards.json`; this
document's final column records physical/device evidence separately. The
registry's `status` and the linked port/evidence documents remain authoritative
for each board. A CI build, artifact checksum, loader compatibility and
physical runtime are separate evidence levels.

The [project status](PROJECT-STATUS.md) records current decisions and evidence.
The [recipient queue](POTENTIAL-FIRMWARE-RECIPIENTS.md) is a separate research
queue for future donor profiles; it is not a list of the current Builder
targets.

Do not conflate 4A 100M with Gigabit, or equate R3G/R3Gv2 with an unidentified
retail revision. Establish whether Mi-4 and Xiaomi 4 name the same board before
creating another ID. Shared MT7621 does not establish NAND/SPI geometry,
Factory offsets, Ethernet wiring, GPIO polarity or USB availability.

## Component boundaries

Common package tools and checks belong in tools; shared SoC kernel code comes
from the pinned base. Board-specific DTS, GPIO, Ethernet, flash/image layout,
calibration offsets and radio selection stay in the exact board overlay.
Driver changes remain pinned patches/candidates with explicit application;
never infer runtime support from CONFIG or copied board headers.

WR1200JS retains its existing board.h, board.mk, kernel config and two DTS
files. The validator checks their presence, product/SoC selection and exact
existing partition map. It neither supplies missing kernel includes nor
replaces compiled DTB and image checks in the assembled build.

## Admission procedure

1. Identify physical revision and document source provenance and licenses.
2. Add a pending profile to the existing schema; do not enable the recipe.
3. Verify board/kernel/driver/defaults/backend paths and capability evidence
   using the existing [capability manifests](../tools/wifi-capabilities/boards/).
4. Prove DTS/image format, partition bounds, calibration preservation and
   board-specific wireless features and applicable isolation and IPv4/IPv6 policies.
5. Add and verify an isolated recipe before enabling image admission; require
   device evidence separately before calling a board supported.

For multi-board builds, explicitly bind board ID, config, source
revision, port entry point and image verifier. Give each job an isolated source
tree/ROMFS, retain `fail-fast: false`, and collect requested/effective configs,
checksums, product identity, CRC and partition-bound checks. Admit only after a
complete Linux 4.4 port and image checks; a Linux 3.4 fallback is a separately
labeled product, not a Linux 4.4 board port.

IoT is a separate profile on WR1200JS and R4. Feature admission for another
board depends on its capability evidence. A new board needs validation,
an isolated recipe and a model-specific image verifier before it can join
the build catalog. See the [build system](BUILD-SYSTEM.md) and
[IoT contract](IOT-WIFI-IMPLEMENTATION-CONTRACT.md).
