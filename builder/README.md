# Padavan Classic Builder

Open [Padavan Classic Builder](../.github/workflows/padavan-classic-builder.yml)
in GitHub Actions and select **Run workflow**. Enter a model ID from the
table and choose **All** or one supported profile. Open the completed
run and download the **padavan-classic-builder** artifact. The inner ZIP
contains the selected images, firmware build configs, instructions, component
notices, manifest and SHA256SUMS. The underlying board artifacts retain the
kernel configs and verification reports.

For a build-specific service selection, commit a `.config` override below
`.internal/firmware/boards/custom/` in the same ref, then enter its
repository-relative path in **Config overrides** when running the workflow.
Use only allowlisted service/runtime/web selector lines with `=y` or `=n`.
Leave the input empty for the maintained board/profile configuration. Board
identity, hardware capabilities and profile invariants are not overridable.
See [manual Builder configuration](../docs/BUILD-SYSTEM.md#manual-builder-configuration-overrides)
for syntax, dependency rules and the validation reports included in the ZIP.

Builder compiles and packages profiles admitted by the board catalogue. Choose All to build
every Builder-enabled profile for the model. A successful image build does not imply
physical-device acceptance or compatibility with every bootloader; check the board's
status and port notes before installation. The all-board bundle remains available.

## CI-buildable models

<!-- BEGIN GENERATED BOARD CATALOG -->
**Board registry:** 19 records; 19 build-enabled; 0 not build-enabled; 0 in development. Source: [boards.json](../.internal/firmware/boards/boards.json).

| Model | Builder ID | Platform | Profiles | Linux | Registry status |
| --- | --- | --- | --- | --- | --- |
| YOUHUA WR1200JS | `wr1200js` | MT7621 | [Standard](../docs/ROUTER-PROFILES.md#wr1200js-standard), [SQM](../docs/ROUTER-PROFILES.md#wr1200js-sqm), [IoT](../docs/ROUTER-PROFILES.md#wr1200js-iot) | 4.4.302 | `image-build-verified; device-runtime-pending` |
| Xiaomi Mi WiFi Mini (R1CM) | `mi-mini` | MT7620 | [Standard](../docs/ROUTER-PROFILES.md#mi-mini-standard), [SQM](../docs/ROUTER-PROFILES.md#mi-mini-sqm); [Release #101](https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/mi-mini-r1cm-build101) | 4.4.302 | `two-profile-candidate; not-tested-on-hardware` |
| Xiaomi Mi Router 4 (R4) | `mi-4` | MT7621 | [Standard](../docs/ROUTER-PROFILES.md#mi-4-standard), [SQM](../docs/ROUTER-PROFILES.md#mi-4-sqm), [IoT](../docs/ROUTER-PROFILES.md#mi-4-iot) | 4.4.302 | `three-profile-candidate; not-tested-on-hardware` |
| ASUS RT-AC1200GU | `rt-ac1200gu` | MT7621 | [Standard](../docs/ROUTER-PROFILES.md#rt-ac1200gu-standard), [SQM](../docs/ROUTER-PROFILES.md#rt-ac1200gu-sqm), [IoT](../docs/ROUTER-PROFILES.md#rt-ac1200gu-iot) | 4.4.302 | `three-profile-candidate; not-tested-on-hardware` |
| SNR-CPE-ME1 | `snr-me1` | MT7621 | [Standard](../docs/ROUTER-PROFILES.md#snr-me1-standard), [SQM](../docs/ROUTER-PROFILES.md#snr-me1-sqm), [IoT](../docs/ROUTER-PROFILES.md#snr-me1-iot) | 4.4.302 | `three-profile-candidate; not-tested-on-hardware` |
| Xiaomi Mi Router 3G v2 | `mi-r3gv2` | MT7621 | [Standard](../docs/ROUTER-PROFILES.md#mi-r3gv2-standard), [SQM](../docs/ROUTER-PROFILES.md#mi-r3gv2-sqm), [IoT](../docs/ROUTER-PROFILES.md#mi-r3gv2-iot); [Standard, SQM and IoT CI image and ZIP verification](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52954617642) | 4.4.302 | `ci-image-verified; not-tested-on-hardware` |
| Xiaomi Mi Router 3G | `mi-r3g` | MT7621 | [Standard](../docs/ROUTER-PROFILES.md#mi-r3g-standard), [SQM](../docs/ROUTER-PROFILES.md#mi-r3g-sqm), [IoT](../docs/ROUTER-PROFILES.md#mi-r3g-iot) | 4.4.302 | `three-profile-candidate; not-tested-on-hardware` |
| Lenovo Newifi D1 | `newifi` | MT7621 | [Standard](../docs/ROUTER-PROFILES.md#newifi-standard), [SQM](../docs/ROUTER-PROFILES.md#newifi-sqm), [IoT](../docs/ROUTER-PROFILES.md#newifi-iot) | 4.4.302 | `three-profile-candidate; not-tested-on-hardware` |
| D-Team Newifi D2 | `newifi3` | MT7621 | [Standard](../docs/ROUTER-PROFILES.md#newifi3-standard), [SQM](../docs/ROUTER-PROFILES.md#newifi3-sqm), [IoT](../docs/ROUTER-PROFILES.md#newifi3-iot) | 4.4.302 | `three-profile-candidate; not-tested-on-hardware` |
| TOTOLINK A3004NS | `a3004ns` | MT7621 | [Standard](../docs/ROUTER-PROFILES.md#a3004ns-standard), [SQM](../docs/ROUTER-PROFILES.md#a3004ns-sqm), [IoT](../docs/ROUTER-PROFILES.md#a3004ns-iot) | 4.4.302 | `three-profile-candidate; not-tested-on-hardware` |
| Lenovo Newifi Mini (Y1) | `newifi-mini` | MT7620 | [Standard](../docs/ROUTER-PROFILES.md#newifi-mini-standard), [SQM](../docs/ROUTER-PROFILES.md#newifi-mini-sqm); [CI verified](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/51677130474) | 4.4.302 | `two-profile-candidate; not-tested-on-hardware` |
| Xiaomi Mi Router 3 (SPI) | `mi-3-spi` | MT7620 | [Standard](../docs/ROUTER-PROFILES.md#mi-3-spi-standard), [SQM](../docs/ROUTER-PROFILES.md#mi-3-spi-sqm) | 4.4.302 | `two-profile-candidate; not-tested-on-hardware` |
| Xiaomi Mi Router 3 | `mi-3` | MT7620 | [Standard](../docs/ROUTER-PROFILES.md#mi-3-standard), [SQM](../docs/ROUTER-PROFILES.md#mi-3-sqm) | 4.4.302 | `two-profile-candidate; not-tested-on-hardware` |
| ASUS RT-N56U A1 | `rt-n56u` | RT3883 | [Standard](../docs/ROUTER-PROFILES.md#rt-n56u-standard) | 4.4.302 | `one-profile-candidate; not-tested-on-hardware` |
| ASUS RT-N56U B1 | `rt-n56ub1` | MT7621 | [Standard](../docs/ROUTER-PROFILES.md#rt-n56ub1-standard), [SQM](../docs/ROUTER-PROFILES.md#rt-n56ub1-sqm), [IoT](../docs/ROUTER-PROFILES.md#rt-n56ub1-iot) | 4.4.302 | `three-profile-candidate; not-tested-on-hardware` |
| Xiaomi Mi Router 4C (R4CM) | `mi-4c` | MT7628 | [Standard](../docs/ROUTER-PROFILES.md#mi-4c-standard), [SQM](../docs/ROUTER-PROFILES.md#mi-4c-sqm); [CI verified](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52545444969) | 4.4.302 | `ci-image-verified; stock-bootloader-only; device-runtime-pending; breed-image-pending` |
| TP-Link Archer C20 v4 | `archer-c20-v4` | MT7628 | [Standard](../docs/ROUTER-PROFILES.md#archer-c20-v4-standard), [Performance](../docs/ROUTER-PROFILES.md#archer-c20-v4-performance); [Standard and Performance CI image and ZIP verification](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52954617642) | 4.4.302 | `ci-image-verified; stock-bootloader-only; device-runtime-pending` |
| Phicomm K2P (A1/A2) | `k2p` | MT7621 | [Standard](../docs/ROUTER-PROFILES.md#k2p-standard), [SQM](../docs/ROUTER-PROFILES.md#k2p-sqm) | 4.4.302 | `two-profile-candidate; not-tested-on-hardware` |
| ASUS RT-N14U | `rt-n14u` | MT7620 | [Standard](../docs/ROUTER-PROFILES.md#rt-n14u-standard), [SQM](../docs/ROUTER-PROFILES.md#rt-n14u-sqm) | 4.4.302 | `two-profile-candidate; not-tested-on-hardware` |
<!-- END GENERATED BOARD CATALOG -->

Run the catalog from the repository root.

`python3 builder/cli/catalog.py list`

`python3 builder/cli/catalog.py validate wr1200js Standard`

The model and profile list comes from the canonical board description.
Use a listed model ID and the exact profile label.

After adding a board or changing its configuration, run `python3 builder/cli/catalog.py update-readme`
to regenerate both catalog tables.

The input admission registry in `.internal/firmware/boards/boards.json` is checked against
`builder/schemas/board-registry-v2.schema.json`. Output from `catalog describe`
uses `builder/schemas/board-v1.schema.json`. A registry may hold a
pending board with `build_enabled: false`, a null recipe and no bundle entry.
The Builder list and selection validator expose only admitted boards.

### Inspect a board

Run `python3 -B builder/cli/catalog.py describe mi-r3gv2` to see the
versioned board record, including the firmware size limit, DTS, USB ports,
build configuration and recipe workflow. Optional hardware fields are
`null` when the active registry does not supply them. The firmware size
limit describes the image budget, not the total flash capacity.


### Board development

[Register and verify a new board](docs/adding-a-board.md).

### Repackage a verified build locally

Use a checkout at the artifact's firmware revision. Extract the board
artifact into a staging directory. Keep its `release.json` and board ZIP
together, and leave the board ZIP intact. From the repository root, run:

```sh
python3 -B builder/commands/package.py staging output wr1200js Standard "$(git rev-parse HEAD)"
```

Replace the model and profile with your selection. The packager checks the
artifact revision and verifies the selected TRX against its receipt before
writing the Builder ZIP under `output/`. To verify the delivered files,
extract that ZIP into a new directory and run `sha256sum -c SHA256SUMS`
from inside the extracted directory.

This command uses an existing verified image. Use the Builder workflow
when a fresh cross-compiled image is needed.
