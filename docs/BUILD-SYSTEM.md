# Build system and toolchain

## Active recipe and source assembly

[WR1200JS three-image bundle](../.github/workflows/build-wr1200js-three-images.yml)
runs Standard, SQM factory OFF and diagnostic IoT on one source SHA. Each
profile uses the shared compiler recipe with ccache enabled by default.
Packaging checks each TRX against its CI report before writing the shared ZIP.
See [scope and device evidence](../CHANGELOG.md) for publication status.

[Build selected router firmware](../.github/workflows/build-multiple-boards.yml)
is the manual entry point for one profile. Its board selection comes from
[boards.json](../boards.json). WR1200JS is the active target.

The reusable [WR1200JS recipe](../.github/workflows/build-padavan-4.4-wr1200js.yml)
assembles Linux 4.4 from vipshmily/padavan-4.4 at
c25283e915a2a00a763774dd255b14aff997285e, donor nilabsent/padavan-ng at
d2c5846299949c57a4e867284069900b561dd2a4 and this repository's explicit overlay
and transformation scripts. [sources.lock.json](../sources.lock.json) records
provenance. The local reference snapshots are not a complete build tree.

The manual board-selection workflow validates repository layout and profile
inputs before compiling. The image checks run in the shared build recipe.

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

With a fresh cache, the preparer verifies and installs five direct archives
and twelve nested archives from sources/archives, including ZeroTier's pinned
git-archive tar. The ZeroTier package recipe verifies the tar checksum and
embedded Git commit ID, then prepares it without git fetch. Missing or mismatched archives fail the command.
The command passed with these sixteen archives in a test SDK directory at
revision `e8eb40b1`. A full build still needs the pinned SDK, donor sources, host dependencies and
toolchain. The WSL source bundle for ZeroTier is stored outside this repository.
End-to-end compilation and TRX packaging with networking disabled remain
unverified.

### Prepare ZeroTier offline

The ZeroTier recipe expects commit `fe29cd88886e4f58547ba7f740b2d73eb49ab222`
in a Git checkout. Use a readable local bare mirror that contains this commit.
Set `mirror` to its absolute path and `package` to the prepared SDK directory
`trunk/user/zerotier`.

```sh
GIT_CONFIG_COUNT=1 \
GIT_CONFIG_KEY_0="url.file://$mirror.insteadOf" \
GIT_CONFIG_VALUE_0=https://github.com/zerotier/ZeroTierOne.git \
unshare -Urn make -C "$package" source_test
```

The URL mapping applies only to this command. If the backup mirror belongs to
another user and Git rejects it, use a temporary copy owned by the build user.
At revision `4293d8f0`, source preparation succeeded in a clean package
directory with networking disabled. A second run reused the prepared checkout
without the URL mapping. MIPS compilation was outside this check.

On CI failure, inspect the failure-monitor report when available and verify
its suspected cause against the original failed step/artifact. Never blindly
rerun or modify source from a bounded monitor excerpt. Follow separate
standard/optional lanes and exact SHA/input deduplication in [AGENTS.md](../AGENTS.md).
Full firmware/kernel/module builds run on GitHub; local checks stay lightweight.

The [architecture](REPOSITORY-ARCHITECTURE.md) and
[board admission contract](BOARD-PROFILE-ARCHITECTURE.md) identify source,
profile, image and runtime boundaries. Legacy 3.4 workflows under
[the archive](archive/legacy-3.4/) are historical, not active recipes.
