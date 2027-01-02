# Repository structure

Canonical architecture: [REPOSITORY-ARCHITECTURE.md](REPOSITORY-ARCHITECTURE.md).
[Builder](../builder/README.md) is the user entry point. The
[internal migration report](../.internal/engineering-docs/migrations/BUILDER-MIGRATION-STATUS.md)
tracks the remaining work and compatibility paths.

The repository root is intentionally kept small: only `README.md`, `AGENTS.md`,
`.gitignore` and `.gitattributes` remain as files. The five remaining directories are
`.github/`, `.internal/`, `builder/`, `docs/` and `tools/`. The root `AGENTS.md` holds
agent instructions, `.github/` contains GitHub automation, and `.internal/` holds
internal implementation and engineering records. `builder/`, `docs/` and `tools/`
remain stable user/developer entry paths until a separate compatibility audit proves
they can be moved safely. Contributor guidance is under `.github/`, the changelog
is under `docs/history/`, and operational firmware materials are grouped under
`.internal/firmware/`. Project Agent Skills are maintained in the pinned
[central Skills repository](https://github.com/Andrzej1973/padavan-cc-switch-skills).

WR1200JS uses Classic in all three released profiles. Standard includes Main and
Guest Wi-Fi. The SQM image adds CAKE/SQM with factory OFF. The IoT image adds
isolated ra2 without CAKE/SQM. Physical IoT acceptance is based on build #1704.
See [release changes and verification](../docs/history/CHANGELOG.md).

```text
builder/                          model catalog CLI, public schemas, package entry point
.internal/
  firmware/boards/                canonical board manifest and catalog adapter
  build-engine/                   selection, preparation, compilation and packaging
  engineering-docs/               migration records and engineering audits
  tests/                          Builder and repository regression checks
.internal/firmware/boards/boards.json                       canonical board, product, profile, platform, hardware and bundle descriptions
.internal/firmware/boards/profiles/                    requested board configs + donor reference/
.internal/firmware/dependencies/manifests/ owned dependency manifests
.internal/firmware/dependencies/sources.lock.json                 provenance, revisions, hashes, owned copies
.internal/firmware/dependencies/sources/archives/                 exact durable source inputs, not build output
.internal/firmware/toolchains/wr1200js/ source-build compiler recipe/config
.internal/firmware/overlay/padavan-4.4/
  trunk/                          active source replacements and board/DTS files
  ports/                          explicitly integrated package ports
  patches/                        named version-sensitive source patches
  scripts/                        ordered base transformations and image checks
  candidates/                     isolated experiments, not implicit production
tools/
  board-catalog.py                stable CI selector wrapper
  repository/                     shared profile/path validation and audit
  iot/, band-steering/, ...        feature-scoped generators and checks
.internal/firmware/reference/boards/                 donor snapshots for review only
.internal/firmware/third_party/                      vendored components with original notices
.github/workflows/                build, comparison, ABI and diagnostics lanes
docs/
  README.md                       navigation
  evidence/                       smallest durable dated verification evidence
  runtime/                        historical device observations
  history/, archive/              historical checkpoints and old workflows
docs/PROJECT-STATUS.md current project coordination
```

## Build entry points

| Step | Entry point |
| --- | --- |
| Build a selected model and profile | [Padavan Classic Builder](../.github/workflows/padavan-classic-builder.yml) |
| Assemble the admitted board packages | [Router firmware bundle](../.github/workflows/router-firmware-bundle.yml) |
| Build the three WR1200JS profiles and package one ZIP | [WR1200JS three-image bundle](../.github/workflows/build-wr1200js-three-images.yml) |
| Manually build a single WR1200JS firmware profile | [Build selected router firmware](../.github/workflows/build-multiple-boards.yml) |
| Build WR1200JS from the selected revision and publish checks and artifacts | [WR1200JS reusable workflow](../.github/workflows/build-padavan-4.4-wr1200js.yml) |
| Inspect the requested profile | [WR1200JS build configuration](../.internal/firmware/boards/profiles/wr1200js.config) |
| Trace pinned source inputs and the compiler | [Source lock](../.internal/firmware/dependencies/sources.lock.json) and [build system](BUILD-SYSTEM.md) |
| Inspect the overlay applied to the SDK | [Padavan 4.4 overlay](../.internal/firmware/overlay/padavan-4.4/) |

## Where to find the equivalents of the upstream directories

In [nilabsent/padavan-ng](https://github.com/nilabsent/padavan-ng), the root
directories expose the firmware source, compiler and bootloader. In this
repository the corresponding entry points are:

- Firmware source and board changes: [SDK overlay](../.internal/firmware/overlay/padavan-4.4/trunk/) and [pinned sources](../.internal/firmware/dependencies/sources.lock.json).
- Compiler: [WR1200JS toolchain recipe](../.internal/firmware/toolchains/wr1200js/) and [build system](BUILD-SYSTEM.md).
- Bootloader materials: [bootloaders](../.internal/firmware/bootloaders/).
- User instructions and changes: [documentation index](README.md) and [changelog](../docs/history/CHANGELOG.md).

## Stage 2 layout decisions

The firmware recipes assemble Linux 4.4.302 from pinned sources and the
Padavan 4.4 overlay. The active source paths are
`.internal/firmware/overlay/padavan-4.4/trunk/`, `.internal/firmware/toolchains/wr1200js/` and the board
registries above. The Builder CLI resolves admitted models by board ID
and delegates to the existing recipes. Bootloader reference files are
maintained separately from firmware image assembly.

The standalone IE length and slot lookup models now live in `tools/iot/`,
alongside the checks they support. Their active navigation is in
[Local Nim helper notes](LOCAL-NIM-HELPER-NOTES.md). CI has no direct
references to either old root path. Historical records retain their original
command paths.

Generated assembled source, ROMFS, compiler trees, extracted CI artifacts and
native fixture binaries belong in runner/temp directories, not new permanent
source directories. Preserve uncertain/unowned local files. Phase scratch cleanup
is narrow and does not delete backups, references or unfinished work.

A local baseline inventory enumerated text-file nilabsent mentions, exact
duplicate groups, directory counts/sizes and source-path dependencies. Its raw
untracked-path list is retained locally because it includes owner-provided and
unfinished workspace material; it is not a repository artifact. Duplicate bytes
in donor snapshots or dated evidence are not automatically redundant: deleting
them can break provenance or citations.
The [Padavan NG transformation plan](PADAVAN-NG-TRANSFORMATION-PLAN.md) describes the staged architecture; the [Phase 1 report](REPOSITORY-MIGRATION-REPORT.md) records the completed no-mass-move decision.
