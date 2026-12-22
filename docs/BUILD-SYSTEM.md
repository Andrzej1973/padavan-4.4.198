# Build system and toolchain

## Active recipe and source assembly

[WR1200JS three-image bundle](../.github/workflows/build-wr1200js-three-images.yml)
runs Standard, SQM factory OFF and IoT on one source SHA. Each
profile uses the shared compiler recipe with ccache enabled by default.
Packaging checks each TRX against its CI report before writing the shared ZIP.

[Router firmware bundle](../.github/workflows/router-firmware-bundle.yml) is
the automatic build on main. It bundles the release ZIP of every board in
[boards.json](../boards.json) with `build_enabled` and a `bundle` entry
(WR1200JS, Mi Mini and Xiaomi R4). After each push to main it rebuilds only
the boards with a file matching their `bundle.paths` changed since the
revision of their ZIP in the previous bundle; the other ZIPs are reused from
the run that built them. `manifest.json` in the bundle records each board's
revision, run, build number and file SHA-256. A manual dispatch can rebuild
every board. Publishing a release stays a manual dispatch of the board's own
workflow with publish_release.

Build numbers continue the release numbering. For a board whose bundle entry
has `release_tag_prefix` (WR1200JS `wr1200js-classic-build`, Mi Mini
`mi-mini-r1cm-build`), a rebuild gets N+1, where N is the larger of its newest
GitHub release `<prefix>N` and its build in the previous bundle; the bundle
job passes it as `firmware_build_number`, and assembly checks it against the
artifact's `release.json`. A reused ZIP keeps its number. A board's own
workflow run on its own keeps using its run number.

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

### Public firmware ZIP layout

Use the WR1200JS release layout for every Classic bundle. Each supported
profile has one folder with an identically named TRX and firmware config and
an `Інструкція.md` file. Put the English and Ukrainian ra2 guides in the IoT
folder and applicable distribution notices in `Notices/`. Keep
`SHA256SUMS` at the archive root. Keep CI logs, internal kernel configs and
verification reports in GitHub Actions artifacts. A single-profile board
uses one folder with the same three files.

For every new recipient, call `classic_profile_zip` from
`tools/package-wr1200js-release.py` in the board's packaging workflow after
its image checks pass. The shared firmware bundle verifies rebuilt archives
for matching TRX/config names, profile instructions, both IoT guides and the
root checksum manifest. It keeps existing artifacts eligible for reuse until
their board is rebuilt.

Before accepting a bundle, inspect the SquashFS inside every release TRX,
including reused images. Compare service selections from the board config and
the effective profile config with the installed executables. Band Steering
requires both binaries on all boards. Add a ROMFS check for every newly
admitted service, including its binaries and any required driver, backend,
Classic assets or defaults. Keep the board-specific ABI, driver, runtime
contract and profile checks. An enabled selector and a successful package job
alone do not prove that the service was included.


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

## Preserved control and source-built candidate

The control compiler remains GCC 10.5/uClibc 1.0.43. Its hash-pinned archive is
preserved in this account's build-toolchains-v1 release and reused through the
Actions cache/API asset path. The historical foreign download URL is
provenance, not the intended normal source. K2P diagnostics use a distinct
preserved compiler; their images are never WR1200JS acceptance evidence.

[Toolchain recipes](../toolchains/) and [toolchain tools](../tools/toolchain/)
produce an independent GCC 10.5/uClibc 1.0.48/Linux 4.4.198 candidate. Source
build run 42467546674 succeeded; its publish job was skipped, so its Actions
artifact must not be described as a published compiler release.

[Compiler A/B](../.github/workflows/compare-toolchain-firmware.yml) builds
control and candidate at one source SHA and compares requested/effective
config hashes, image metadata, ELF inclusion, architecture/ABI, interpreter
and dependency metadata. File hash/size changes are reported separately.
The comparison does not establish physical stability. Promote the development
compiler only after software results and review; the owner deferred physical
acceptance until IoT and the new WebUI are ready.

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
