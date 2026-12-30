# Build system and toolchain

## Manual packager workflow — no firmware Releases

[WR1200JS three-image bundle](../.github/workflows/build-wr1200js-three-images.yml)
runs Standard, SQM factory OFF and IoT on one source SHA. Each
profile uses the shared compiler recipe with ccache enabled by default.
Packaging checks each firmware image against its CI report before writing the shared ZIP; TP-Link v3 packages also verify the matching recovery image.

The [Router firmware package bundle](../.github/workflows/router-firmware-bundle.yml)
runs only after a manual dispatch from `main`. It does not run on push and has
no GitHub Release or Packages job. `rebuild_all` defaults to true, so the
manual run invokes the enabled board workflows and their board-specific
packagers. Each new firmware takes the next build number. To replace the ZIP of a
published release instead, list its board in `keep_number`, for example
`wr1200js,mi-mini`: the board is rebuilt under its highest tagged number.

Each board ZIP is created by its packager after the firmware image(s), any required recovery image, source revision,
service report, toolchain receipt and SHA-256 checks pass. The aggregate job
collects the packager-created ZIPs and writes `manifest.json` and `SHA256SUMS`;
it does not create a firmware Release or release tag. The
`router-firmware-bundle` Actions artifact contains all board ZIPs and is kept
for three days. Download it from the manual run and save it locally before
expiry. The bundle covers all enabled profiles: Standard, SQM and IoT where supported on MT7621/MT7620A/MT7628AN; Standard and Performance on TP-Link Archer C20 v4; and Standard on RT3883 (ASUS RT-N56U A1). SNR-ME1 passes its MT7610E 802.11v image gate. Archer C20 v4 packages include a TP-Link v3 update `.bin` and its checksummed `tp_recovery.bin`; both target the stock v4 bootloader and do not imply physical-device acceptance.

Current full firmware/kernel compilation runs on the GitHub Actions runner,
consistent with the repository build policy. The user downloads and stores the
verified ZIP locally after the manual run. A complete local cross-toolchain
build procedure is not currently provided; do not describe the Actions build
as a local compilation.

## Ubuntu build-host packages

The WR1200JS CI workflow installs these Ubuntu host packages. They provide
build tools and utilities used by the current recipes.

```sh
sudo apt-get update
sudo apt-get install --no-install-recommends -y \
  autoconf automake autopoint cmake bison build-essential flex \
  gawk gettext git gperf libtool libtool-bin pkg-config fakeroot \
  kmod cpio texinfo help2man libncurses-dev zlib1g-dev \
  libsqlite3-dev gcc-multilib curl dos2unix unzip wget xxd \
  libltdl-dev libgcrypt20-dev libgmp-dev libmpfr-dev \
  libarchive-tools libblkid-dev python3-docutils ccache \
  squashfs-tools qemu-user-static dnsutils iptables proot
```

The dependency list comes from
[`install-wr1200js-build-deps.sh`](../tools/install-wr1200js-build-deps.sh).
It prepares the Ubuntu host. It does not supply the pinned SDK, donor tree,
source archives or MIPSel toolchain. A complete local cross-toolchain build
procedure has not been verified. Full firmware builds currently run in GitHub
Actions.

Package build numbers continue the historical sequence. For a board whose
bundle entry has `release_tag_prefix`, a firmware-input change gets N+1, where
N is the largest matching historical Git tag and build number in the previous
bundle. The workflow does not create new Git tags or Releases. The selector
passes the chosen number as `firmware_build_number`. A reused ZIP or a
documentation-only repack keeps its number.

To add a board with a ready port: give it `build_enabled`, a recipe and a
`bundle` entry (its callable workflow, packager ZIP artifact, image input paths
and `release_tag_prefix` for its package build-number sequence), make the
workflow callable with a `firmware_build_number` input when numbered, and add
its job to the manual bundle workflow.
`tools/repository/check-audit.py` rejects a buildable board without them.
See [scope and device evidence](../docs/history/CHANGELOG.md) for package and hardware-test status.

[Build selected router firmware](../.github/workflows/build-multiple-boards.yml)
is the manual entry point for one WR1200JS profile. It filters the catalog
by the WR1200JS recipe. The shared router firmware bundle uses the separate
board recipes declared in [.internal/firmware/boards/boards.json](../.internal/firmware/boards/boards.json).

The reusable [WR1200JS recipe](../.github/workflows/build-padavan-4.4-wr1200js.yml)
assembles Linux 4.4 from vipshmily/padavan-4.4 at
c25283e915a2a00a763774dd255b14aff997285e, donor nilabsent/padavan-ng at
d2c5846299949c57a4e867284069900b561dd2a4 and this repository's explicit overlay
and transformation scripts. [.internal/firmware/dependencies/sources.lock.json](../.internal/firmware/dependencies/sources.lock.json) records
provenance. The local reference snapshots are not a complete build tree.

The manual board-selection workflow validates repository layout and profile
inputs before compiling. The image checks run in the shared build recipe.

### Package notes for each board

Packager-generated `release-notes.md` and `release.json` are package metadata;
they do not publish a GitHub Release. Write the notes in English. Compare the
candidate with the previous published or tagged firmware build for that board.
Record both tags or full source revisions and link to the previous build. When
the board has multiple profiles, describe shared changes once and identify
affected profiles for each profile-specific change.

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

WR1200JS also supports Band Steering (off by default), WAN reassignment to a LAN port, WireGuard/WG2, AmneziaWG and Zapret2. [Changelog](../docs/history/CHANGELOG.md)

## Install WR1200JS

1. Confirm that the label on the router says **YOUHUA WR1200JS**. Choose
   Standard, SQM or IoT from the [profile descriptions](#wr1200js-profiles).
2. Run the manual **Router firmware package bundle** from `main` and download
   the `router-firmware-bundle` Actions artifact. Save it locally before the
   three-day artifact retention expires. Extract the `wr1200js` board ZIP and
   run `sha256sum -c SHA256SUMS` from that package before choosing a TRX.
3. For an update from Padavan, back up your settings and use
   **Administration → Firmware Upgrade** to upload the selected TRX.
   Keep the router powered and wait for it to restart.
4. For a first installation from stock firmware or for recovery, identify
   the installed bootloader and follow its recovery procedure.
   [Breed files and notes](../.internal/firmware/bootloaders/breed/README.md)

[Router and service setup](setup/WR1200JS.md) ·
[IoT guide in Ukrainian](WR1200JS-RA2-USER-GUIDE-UK.md) ·
[IoT guide in English](WR1200JS-RA2-USER-GUIDE-EN.md)

## Manually edited board configurations

The Builder redesign must support a manually dispatched build from a
committed edit to the selected board's configuration. The build request is
the selected Git ref resolved to one SHA, the board ID, the requested
profile and the configuration tracked at that SHA. In a fork, commit and
push the edit before choosing its branch in **Run workflow**.

### Current behavior

Builder already selects the board and profile before compilation. The
recipient recipe applies the selected profile to its board configuration,
and both build families retain effective configurations. A manual change
to the service list can still fail before compilation because the
recipient workflow compares every board with WR1200JS Standard. A local
reproduction with the Mi Mini preset and only iPerf3 switched off fails
that parity check. Some image gates also require specific default services.
Arbitrary supported service selections therefore need implementation and
image-level verification.

### Test evidence

The manual [Mi Mini build 17](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52487418762)
at `a18f5d4baf8295242588807074e051dca2d024dc` produced Standard and SQM
from a board config with iPerf3 switched off. The downloaded ZIP passed
its checksum manifest. Both effective configs exclude iPerf3, and only
the SQM config includes CAKE/SQM. ZIP SHA-256:
`4567058b838f237f8507d34b8c98bb2abd106b067c57a223544b89d0fcedbfa6`.
This run covers the iPerf3 change on these two recipient profiles.
The [WR1200JS follow-up](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52495961565)
at `1b68056c7a55e7120ef3be66a286d759129088cb` passed Standard, SQM and IoT.
All three image reports confirm that iPerf3 and its HTTP observer are absent.
The downloaded ZIP passed all 27 checksums, including the TRX and effective
configuration hashes for each profile. Only SQM enables CAKE/SQM. ZIP SHA-256:
`742bce913698f789396760ae8dd6212bb7054d72a5396f9761b80d92242ce7b8`.
This verifies the iPerf3 toggle. Other custom service combinations remain
subject to their own dependency and image checks.

### Build and verification contract

1. Read the selected board's configuration at the dispatched SHA. Validate
   selector names and values, duplicate entries, dependencies and hardware
   capabilities. Report an incompatible setting by name. Keep the
   canonical configuration file intact and prepare a per-job copy.
2. Apply only the selected profile's invariants. Standard excludes
   CAKE/SQM and the isolated IoT network. SQM includes CAKE/SQM with factory
   state OFF and excludes the isolated IoT network. IoT includes the
   isolated ra2 network and excludes CAKE/SQM. All expands to the profiles
   admitted for the board and builds each independently. Preserve the
   remaining supported user selections. Detect conflicts between the
   request and profile or board requirements before compilation.
3. Record the original input, the requested configuration after profile
   selection, the effective firmware and kernel configurations, the Git SHA,
   and any derived settings. Reject a build when a requested supported
   setting silently disappears or an excluded service is included.
4. Drive image checks from the validated effective configuration. Confirm
   required dependencies, modules, binaries, backend, and Classic WebUI
   for enabled services. Check absence of the corresponding endpoints and
   components for excluded services where they are feature-specific.
   Always enforce image identity, flash budget, checksums and profile
   invariants. A separate repository check can continue to enforce parity
   for maintained defaults.
5. Package only verified images. Bind each image, any required recovery file, effective config, guide and
   manifest to the same SHA, model and profile. Generate the guide from
   the effective config and publish the resulting ZIP as an Actions
   Artifact. Keep the build manually dispatched.
6. Verify with a supported optional-service toggle on WR1200JS and a
   recipient, exercising Standard, SQM and IoT on boards that admit them.
   Check the resulting firmware image and WebUI. Negative tests must reject invalid
   selectors, missing dependencies and incompatible hardware or profile
   requests. Recheck the maintained defaults before accepting the change.

## Build in a fork

Fork the repository. Open **Actions** in your fork and enable workflows if
GitHub asks. Use `main` for the shared package workflow. The manual
**Router firmware package bundle** rebuilds all enabled boards by default and
returns packager-created board ZIPs in a temporary `router-firmware-bundle`
artifact. It never creates a firmware Release. The artifact is retained for
three days, so download and store it locally after the run.

Use a fresh checkout of the fork to inspect the build inputs. In
`.internal/firmware/boards/boards.json`, the board ID is `wr1200js` and its base configuration is
`.internal/firmware/boards/profiles/wr1200js.config`. Switch the checkout to the commit you intend
to build and record its full SHA with `git rev-parse HEAD`. Select a published
commit on the fork's `main` branch when dispatching the workflow.

- **All supported board packages:** manually run **Router firmware package
  bundle** from `main`. The workflow invokes each board workflow and each board
  packager creates its own ZIP from verified profiles. Download the single
  `router-firmware-bundle` artifact to get all board ZIPs and the manifest.
  No GitHub Release is created. The IoT profile is accepted on WR1200JS under
  report 1704; image checks still apply to this new build. The compiler,
  dependency cache and ccache are pinned by the workflows.
- **Standard or SQM only:** run **Build selected router firmware**, select
  `wr1200js` and choose `excluded` for Standard or `profile` for SQM. Leave
  `verification_revision` blank. The workflow takes the revision from the ref.

In the resulting run, confirm the displayed commit matches the selected main
SHA. Download and save `router-firmware-bundle`, then extract the ZIP for the
board you intend to use. Check `SHA256SUMS` before selecting a TRX. The bundle
manifest records each board's source revision, build number, artifact files
and hashes. Open the **Summary** tab for the build result. The workflow does
not publish firmware Releases or Packages.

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

[Owned dependency manifest](../.internal/firmware/dependencies/manifests/owned-build-dependencies.json) pins
mbedTLS, libqrencode, PCRE2 and AmneziaWG. Their small source archives are in
[.internal/firmware/dependencies/sources/archives](../.internal/firmware/dependencies/sources/archives/); the preparer verifies SHA256 and seeds
package caches without a network fallback. This does not imply that all other
base/donor inputs are offline or mirrored.

### Prepare package archives offline

Given an assembled SDK tree and a local directory containing the files in the
[WR1200JS nested source manifest](../.internal/firmware/dependencies/manifests/wr1200js-nested-source-archives.json),
run from the project root:

```sh
python3 -B tools/prepare-owned-build-dependencies.py /path/to/assembled-sdk /path/to/archive-cache --wr1200js-nested-bundle /path/to/wr1200js-offline-source-bundle
```

With a fresh cache, the preparer verifies and installs five direct and twelve
nested archives from .internal/firmware/dependencies/sources/archives. The ZeroTier package recipe verifies its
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
