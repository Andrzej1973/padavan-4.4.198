# Board profile architecture

The admission registry is [boards.json](../boards.json). Package selection in
[configs.build](../configs.build/) does not by itself supply a board port.
The stable selector [board-catalog.py](../tools/board-catalog.py) delegates
validation to [board_catalog.py](../tools/repository/board_catalog.py).

## Catalog source boundary

The Builder currently joins two active sources by the stable board `id`.
`boards.json` supplies public display names, admission, config paths, bundle
metadata and build status. `tools/recipient/boards.json` supplies recipient
recipe metadata, including the firmware product key, image model string,
hardware revision, SoC, DTS, port map and USB count. The adapter exposes the
combined record to the CLI and generates the README tables.

These names have separate jobs. The `boards.json` `name` is shown to users.
The recipient registry key selects the firmware product and config. Its
`model` value is used by image checks as the image model string. For example,
Builder ID `mi-4` is displayed as `Xiaomi Mi Router 4 (R4)`, maps to recipe
product `MI-4`, and retains the image model string `Xiaomi 4`. Builder ID
`newifi3` is displayed as `D-Team Newifi D2` and maps to recipe product
`NEWIFI3`.

Future catalog consolidation should preserve these identities, generated
outputs, workflow bindings and profile selections. Move a field only after
all readers and packagers have an adapter and regression tests show equivalent
records and build inputs.

| Board | SoC and board evidence | Build admission | Physical evidence |
| --- | --- | --- | --- |
| WR1200JS | MT7621, SPI16M DTS, MT7603E/MT7612E | Standard, SQM and IoT | IoT acceptance credited to build #1704 under the [release policy](WR1200JS-RELEASE-BASELINE.md) |
| Mi Mini (R1CM) | MT7620, exact R1CM profile | Model-specific image and pre-release | Not tested on hardware |
| Mi Router 4 (R4) | MT7621, MI-4 NAND DTS and radio modules | Three profiles and pre-release | Not tested on hardware |

The [project status](PROJECT-STATUS.md) links to the current releases. The
[recipient queue](POTENTIAL-FIRMWARE-RECIPIENTS.md) lists planned boards with
donor evidence separately from the active registry.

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
