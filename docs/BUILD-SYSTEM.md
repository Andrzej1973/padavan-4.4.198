# Build system and toolchain

## Active recipe and source assembly

[WR1200JS three-image bundle](../.github/workflows/build-wr1200js-three-images.yml)
runs Standard, SQM factory OFF and IoT on one source SHA. Each
profile uses the shared compiler recipe with ccache enabled by default.
Packaging checks each TRX against its CI report before writing the shared ZIP.

[Router firmware bundle](../.github/workflows/router-firmware-bundle.yml) is
the automatic build on main. It bundles the release ZIP of every board in
[boards.json](../boards.json) with `build_enabled` and a `bundle` entry
(WR1200JS, Mi Mini, Xiaomi R4, ASUS RT-AC1200GU, SNR-CPE-ME1 and Xiaomi Mi Router 3G v2). After each push to main it rebuilds only
the boards with a file matching their `bundle.paths` changed since the
revision of their ZIP in the previous bundle; the other ZIPs are reused from
the run that built them. `manifest.json` in the bundle records each board's
revision, run, build number and file SHA-256. A manual dispatch can rebuild
every board. To publish new prereleases, manually run the bundle from main
with `publish_releases=true`. Existing ZIPs are reused when every board
already has a successful artifact for the exact main SHA. If the last
successful bundle is older, also set `rebuild_all=true`. One aggregate release
job waits for the full bundle audit, then validates every ZIP, SHA-256 file,
source revision, build number, hardware label and SSP receipt before creating
any release. Child board workflows only build and package artifacts.
Push-triggered runs keep publication disabled.

Build numbers continue the release numbering. For a board whose bundle entry
has `release_tag_prefix`, a firmware-input change gets N+1, where N is the
largest matching Git tag, existing GitHub Release tag and build number in the
previous bundle. Retained Git tags keep the sequence monotonic after an old
Release page is removed. The selector passes the chosen number as
`firmware_build_number`. A reused ZIP or a documentation-only repack keeps its
number.

To add a board with a ready port: give it `build_enabled`, a recipe and a
`bundle` entry (its workflow, the release artifact that workflow uploads, the
paths its image depends on, and `release_tag_prefix` if its releases are
numbered), make that workflow callable (`workflow_call`, with a
`firmware_build_number` input when numbered), and add its job to the bundle
workflow and to the `needs` of the bundle job.
`tools/repository/check-audit.py` rejects a buildable board without them.
See [scope and device evidence](../CHANGELOG.md) for publication status.

[Build selected router firmware](../.github/workflows/build-multiple-boards.yml)
is the manual entry point for one WR1200JS profile. It filters the catalog
by the WR1200JS recipe. The shared router firmware bundle uses the separate
board recipes declared in [boards.json](../boards.json).

The reusable [WR1200JS recipe](../.github/workflows/build-padavan-4.4-wr1200js.yml)
assembles Linux 4.4 from vipshmily/padavan-4.4 at
c25283e915a2a00a763774dd255b14aff997285e, donor nilabsent/padavan-ng at
d2c5846299949c57a4e867284069900b561dd2a4 and this repository's explicit overlay
and transformation scripts. [sources.lock.json](../sources.lock.json) records
provenance. The local reference snapshots are not a complete build tree.

The manual board-selection workflow validates repository layout and profile
inputs before compiling. The image checks run in the shared build recipe.

### Release notes for each board

Write the GitHub Release notes in English. Compare the candidate with the
previous published firmware release for the same board. Record both tags or
full source revisions and link to the previous release. When the board has
multiple profiles, describe shared changes once and identify the affected
profiles for each profile-specific change.

Review the full commit range, the effective configs and the verified image
reports. List all firmware and distribution changes, including service and
dependency version changes, Wi-Fi and driver changes, Classic WebUI,
defaults, build or packaging changes that affect users, and any installation
or settings migration steps. Record removals and changed behavior explicitly.
Link the CI run and distinguish software verification from hardware testing.
For a first release, identify the donor and source baseline and describe the
changes from that baseline.


## WR1200JS profiles

- **Standard** — Main and guest Wi-Fi.
- **SQM** — Standard with CAKE/SQM, off by default.
- **IoT** — Standard with an isolated 2.4 GHz IoT network. [Українською](WR1200JS-RA2-USER-GUIDE-UK.md) · [English](WR1200JS-RA2-USER-GUIDE-EN.md)

WR1200JS also supports Band Steering (off by default), WAN reassignment to a LAN port, WireGuard/WG2, AmneziaWG and Zapret2. [Changelog](../CHANGELOG.md)

## Install WR1200JS

1. Confirm that the label on the router says **YOUHUA WR1200JS**. Choose
   Standard, SQM or IoT from the [profile descriptions](#wr1200js-profiles).
2. Get the [firmware from Releases](https://github.com/Andrzej1973/padavan-4.4.198/releases)
   and extract the package. For the three-image ZIP, run
   `sha256sum -c SHA256SUMS` from the extracted directory before choosing a TRX.
3. For an update from Padavan, back up your settings and use
   **Administration → Firmware Upgrade** to upload the selected TRX.
   Keep the router powered and wait for it to restart.
4. For a first installation from stock firmware or for recovery, identify
   the installed bootloader and follow its recovery procedure.
   [Breed files and notes](../bootloaders/breed/README.md)

[Router and service setup](setup/WR1200JS.md) ·
[IoT guide in Ukrainian](WR1200JS-RA2-USER-GUIDE-UK.md) ·
[IoT guide in English](WR1200JS-RA2-USER-GUIDE-EN.md)

## Build in a fork

Fork the repository. Open **Actions** in your fork and enable workflows if
GitHub asks. Use a branch or tag that already contains the workflow you want.
The three-image workflow must also be present on the fork's default branch
for the **Run workflow** control to be available.

Use a fresh checkout of the fork to inspect the build inputs. In
`boards.json`, the board ID is `wr1200js` and its base configuration is
`configs.build/wr1200js.config`. Switch the checkout to the commit you intend
to build and record its full SHA with `git rev-parse HEAD`. Select a published
branch or tag pointing to that commit when dispatching the workflow.

- **All three profiles:** run **WR1200JS three-image bundle** on the selected
  ref. The matrix selects Standard, SQM factory OFF and IoT. IoT is a
  stable profile (accepted on the router, report 1704): the recipe input
  `iot_profile` builds it from the peer82 MT7603 overlay, compiles and
  verifies the module shipped in the TRX, and uploads `WR1200JS-IoT-TRX`.
  The IoT driver archive is kept only when the IoT build or verification
  fails. The three intermediate image artifacts
  are retained for three days so the bundle job can assemble or retry the ZIP.
  The user download is the single ZIP in GitHub Releases. CI uses the
  verified compiler from the toolchain Release, the source dependency cache
  and ccache to reuse build inputs and compilation results.
- **Standard or SQM only:** run **Build selected router firmware**, select
  `wr1200js` and choose `excluded` for Standard or `profile` for SQM. Leave
  `verification_revision` blank. The workflow takes the revision from the ref.

In the resulting run, confirm that the displayed commit matches the recorded
SHA. Download the named firmware artifacts from the run. For Standard and
SQM, `wr1200js-build-inputs.json` records the source SHA, toolchain,
configuration inputs and TRX digest. For IoT, use
`isolated-image-verification.json` and the matching build job evidence.
Compare the TRX size and SHA-256 with the corresponding image report. For
the combined ZIP, extract it and run `sha256sum -c SHA256SUMS` from its root.
Compare the source and toolchain inputs before comparing outputs across runs.
Open the **Summary** tab for the bundle filename, source revision and ZIP
checksum. The build downloads shared public inputs, including the verified
compiler from the upstream project Release. The bundle workflow uses the
fork's standard GitHub Actions token with read permissions. A full run
from a fresh fork is still pending verification.

## Required firmware toolchain

Every current and future firmware profile uses the repository's pinned
GCC 10.5.0/uClibc 1.0.48 MIPSel toolchain with stack-protection runtime
support. The source-built archive is published in
[toolchain-source-ssp-v1](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/toolchain-source-ssp-v1).
Its archive SHA-256 is
96aef96e44acadb0e84a11acdbd164f4a5b2f3803310a70431642d31f2850b1f.
The pinned generator revision is b029270fd2c2e0eb00b770d34b4237ab76037cc4.

The shared WR1200JS build, its three-profile package, additional-board
workflows, and diagnostic target builds install this same toolchain through
the checksum-verified SSP installer. Firmware build evidence records the
toolchain selection and archive digest. The installer checks relocation,
target linkage, runtime symbols, and QEMU user-mode probes before installation.
These checks do not establish physical-device behavior.

The old byte-preserved toolchain releases are retired. Their tags and dated
evidence remain in Git history. Active build configuration, documentation and
release manifests point to the current SSP release. The reproducibility
workflow compares two host builds using this same pinned compiler.

## Package inputs and failure diagnostics

Follow the [port build regression rules](PORT-BUILD-REGRESSION-RULES.md) when adding a router based on WR1200JS. They cover SDK configuration, patch order, compiler cache and image checks.

[Owned dependency manifest](../configs/owned-build-dependencies.json) pins
mbedTLS, libqrencode, PCRE2 and AmneziaWG. Their small source archives are in
[sources/archives](../sources/archives/); the preparer verifies SHA256 and seeds
package caches without a network fallback. This does not imply that all other
base/donor inputs are offline or mirrored.

### Prepare package archives offline

Given an assembled SDK tree and a local directory containing the files in the
[WR1200JS nested source manifest](../configs/wr1200js-nested-source-archives.json),
run from the project root:

```sh
python3 -B tools/prepare-owned-build-dependencies.py /path/to/assembled-sdk /path/to/archive-cache --wr1200js-nested-bundle /path/to/wr1200js-offline-source-bundle
```

With a fresh cache, the preparer verifies and installs five direct and twelve
nested archives from sources/archives. The ZeroTier package recipe verifies its
archive SHA-256 and embedded Git commit ID, then extracts and prepares its
pinned source without git fetch. The seeder and ZeroTier source test passed in
a clean SDK staging tree at revision 0967d970. A complete firmware build still
needs the assembled pinned SDK, donor inputs, host dependencies and toolchain.
End-to-end compilation and TRX packaging with networking disabled remain
unverified.

On CI failure, inspect the original failed step and its build artifacts before retrying or changing source. Follow separate
standard/optional lanes and exact SHA/input deduplication in [AGENTS.md](../AGENTS.md).
Full firmware/kernel/module builds run on GitHub; local checks stay lightweight.

The [architecture](REPOSITORY-ARCHITECTURE.md) and
[board admission contract](BOARD-PROFILE-ARCHITECTURE.md) identify source,
profile, image and runtime boundaries. Legacy 3.4 workflows under
[the archive](archive/legacy-3.4/) are historical, not active recipes.

### Firmware build numbers

The bundle tracks a separate build number for each board. Standard, SQM and
IoT from the same board and bundle use the same number. Only a change to that
board's firmware inputs advances its number. Shared inputs can affect multiple
boards. Unchanged boards reuse the previous artifact and number. A forced
rebuild, replacement of an expired artifact, or documentation-only repackaging
keeps the number when firmware inputs match. The manifest records the build
number and the source revision of each board separately.
