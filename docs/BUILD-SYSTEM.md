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

## CI validation levels

Firmware validation has three levels:

1. **Fast CI — every pull request, drafts included.** It takes about a minute and covers Python and Bash syntax, board/profile/configuration checks, repository structure, source checksums and licensing metadata.
2. **Affected-platform compilation — pull requests that are ready for review.** A draft skips it; **Ready for review** starts it, and each later push repeats it. The selector compares changed files with each enabled board's canonical bundle.paths in the board catalog. It compiles every supported profile for each affected platform: Standard/SQM/IoT where available, Performance on Archer C20 v4, and the three WR1200JS profiles. Documentation-only and repository-audit-only changes do not trigger firmware compilation. Changes to shared recipe, overlay or dependency inputs intentionally select every affected board.
3. **Full firmware verification — nightly on main, and manual before important releases.** Run Full firmware verification / all supported boards from main. The nightly run skips a commit that passed in the last five days. It compiles all build-enabled platforms and every profile without uploading firmware binaries or ZIP artifacts. Keep the successful Actions run URL and source SHA with the release record.

The branch ruleset continues to require the existing Repository checks context. That job is now the final gate: it succeeds only when Fast CI and all selected platform builds succeed. The expensive platform builds run in parallel with Fast CI. A skipped platform build is accepted only when the selector reports no changed inputs for that recipe. On a draft the final job has the name Draft checks (no firmware builds), so a draft never reports the required context and cannot be merged before the builds pass.

For an image for a tester, run [Padavan Classic Builder](../.github/workflows/padavan-classic-builder.yml) for the one board; it compiles and verifies that image without waiting for the other boards.

**Compiler cache.** Only builds on main save ccache data; the nightly verification keeps it fresh. Pull requests and Builder runs on other branches only restore it. There is one cache per board, saved by its Standard profile and limited to 300 MB, and one for each WR1200JS profile, because GitHub keeps 10 GB for the repository. A board without a cache starts from a board with the same SoC.

Pull-request and full-verification builds are evidence-only. The runner compiles and verifies the images locally, but the workflow suppresses firmware, package and diagnostic artifact uploads. This keeps local-only components out of public Actions artifacts. The manually dispatched Router firmware package bundle remains the separate packaging workflow; it is not a substitute for the evidence-only full verification run.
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

The WR1200JS recipe keeps step order, conditions, inputs and artifact handling
in YAML. Its three largest preparation and verification stages are implemented
in `tools/ci/prepare-wr1200js-board.sh`,
`tools/ci/verify-wr1200js-firmware.sh` and
`tools/ci/verify-wr1200js-image-upload.sh`. The board-catalog check runs
`bash -n` against these scripts on pull requests. Smaller inline stages remain
in the workflow for now so later migrations can be reviewed and validated
independently.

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

## Manual Builder configuration overrides

The **Padavan Classic Builder** workflow accepts an optional **Config overrides**
input. It selects a small, reviewed set of service/runtime/web selectors with
exact-image gates, without editing the maintained board/profile config.

1. Add a UTF-8 `.config` file below
   `.internal/firmware/boards/custom/` in the same commit/ref that you plan to
   build. For example:
   `.internal/firmware/boards/custom/my-router.config`.
2. Put one allowlisted `CONFIG_FIRMWARE_INCLUDE_*` service/runtime/web selector
   per line with `=y` or `=n`. `CONFIG_FIRMWARE_ENABLE_*`, component, kernel,
   hardware and profile selectors are not user-overridable. For Shadowsocks,
   change `CONFIG_FIRMWARE_INCLUDE_SSLOCAL` and/or
   `CONFIG_FIRMWARE_INCLUDE_SSREDIR`; the workflow derives the shared
   `CONFIG_FIRMWARE_INCLUDE_SHADOWSOCKS` package selector from those modes,
   so that package selector cannot be overridden directly. Blank lines and
   comments are allowed. Example:
   ```config
   # Disable iPerf3 for this build only.
   CONFIG_FIRMWARE_INCLUDE_IPERF3=n
   ```
3. In Actions, run **Padavan Classic Builder** from that same commit/ref,
   choose the board and profile, and enter the repository-relative file path
   in **Config overrides**. Leave it empty to use the maintained profile
   unchanged.

The override file is read from the selected commit SHA. Builder validates the
path, UTF-8 content, size, selector spelling, duplicates, known dependencies,
board exclusions and hardware capabilities before compilation. Only selectors
with a maintained exact-image gate are accepted; a known historical selector
without a verified image gate is rejected before the build. Do not pass an
arbitrary full `.config`, kernel `CONFIG_*` settings, shell fragments or a
URL.

The workflow UX follows a proven Padavan pattern: the community
[OpenPadavan manual build workflow](https://github.com/OpenPadavan/padavan/blob/d9e469d8e63f19c3a420c9625e562d0e4e6ce392/.github/workflows/build.yml)
uses `workflow_dispatch` for board selection and an optional config input.
This Builder deliberately takes the config from a committed file in the
selected ref rather than accepting arbitrary multiline input, and adds
board/profile constraints plus Kconfig and exact-image verification.

Board identity, USB hardware presence and the profile-owned SQM selector are
not user-overridable. The profile continues to own Standard/SQM/IoT invariants.
The selected override is resolved from the checked-out source config in
the disposable Actions workspace. The workflow may rewrite that workspace's
working copy for the build, but it never commits the generated config back to
the repository. The recipient recipe retains the target board identity in
the requested config and uses a donor-identity copy only during its internal
source preparation.

After Kconfig, the build compares every requested selector with the effective
firmware config. The exact final ROMFS then passes its selected-service,
runtime-feature, target-BusyBox and image gates. A missing dependency, selector
dropped by Kconfig, unexpected image content, or failed report blocks packaging.

Each profile artifact and Builder ZIP includes:
- `firmware-requested.config` — the resolved board/profile config plus overrides;
- `firmware-config-validation.json` — input path/hash, commit SHA, selected board/profile, overrides and pre-build checks;
- `firmware-config-checks.json` — requested versus Kconfig-effective selector checks and config hashes;
- `target-busybox-audit.json` — exact-image service/runtime-feature audit, including manual-config propagation.

These reports and the effective config are covered by the artifact/ZIP checksum
manifest. A successful image build or image audit is software verification only;
it does not establish physical-device acceptance or bootloader compatibility.

## Build in a fork

Fork the repository. Open **Actions** in your fork and enable workflows if
GitHub asks. Use `main` for the shared package workflow. The manual
**Router firmware package bundle** rebuilds all enabled boards by default and
returns packager-created board ZIPs in a temporary `router-firmware-bundle`
artifact. It never creates a firmware Release. The artifact is retained for
three days, so download and store it locally after the run.

Use a fresh checkout of the fork to inspect the build inputs. In
`.internal/firmware/boards/boards.json`, find the selected board ID and its
base/profile config. Switch the checkout to the commit you intend to build and
record its full SHA with `git rev-parse HEAD`. A custom override file must be
committed to that same ref before the workflow is dispatched; enter its
repository-relative path in **Config overrides**.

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
[toolchain-source-ssp-v2](https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/toolchain-source-ssp-v2).
Its archive SHA-256 is
380c54685f82c7956d076712dac716885cbe7ceb1ab48b6d55c8d80e088e9f44.
The pinned generator revision is eea8c55bac381eb0b8a8ddbf61e8830f5c7d6c67.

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
