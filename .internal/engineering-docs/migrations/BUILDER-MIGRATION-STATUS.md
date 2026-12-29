# Padavan Classic Builder migration

## Inventory and public catalog

Inventory baseline: `97c0d42d273d58518dc21ba11282d48470c8dd64`. Git tree: 6,192 tracked entries.
Remote inventory at the start: 85 branch refs, 22 tags, 17 open pull
requests and 22 open issues. Repository ID: `1403265582`.
Untracked workspace files are outside the migration baseline and remain
in place. Reproduce the complete tracked inventory with
`git ls-tree -r --full-tree 97c0d42d273d58518dc21ba11282d48470c8dd64`, which also records file modes and blob IDs.

| Current path | Entries | Destination or retention reason |
| --- | ---: | --- |
| `.agents` | 2 | Preserve repository skills in place |
| `.gitattributes` | 1 | Keep root Git attributes |
| `.github` | 15 | Keep workflows in the required GitHub location |
| `.gitignore` | 1 | Keep root ignore rules |
| `AGENTS.md` | 1 | Keep root agent instructions |
| `docs/history/CHANGELOG.md` | 1 | Keep the changelog under the documentation history; no root-level file |
| `.github/CONTRIBUTING.md` | 1 | GitHub contributor guidance in the supported `.github` location |
| `README.md` | 1 | Keep short product entry point |
| `builder` | 5 | Keep the stable Builder CLI, schemas and user-facing instructions as a small entry point |
| `.internal/firmware/boards/boards.json` | 1 | Canonical admission registry under the firmware board area |
| `.internal/firmware/bootloaders` | 2 | PBR-M1 reference binary and recovery notes; root redirect removed after link migration |
| `.internal/firmware/dependencies/manifests` | 4 | Owned dependency manifests, moved after path audit |
| `.internal/firmware/boards/profiles` | 15 profiles + README + donor reference | Requested board configs; profile paths updated in catalog, recipes and CI |
| `docs` | 842 | Public documentation and navigation; retained as the stable documentation entry path |
| `.internal/firmware/overlay` | 301 | Active firmware overlay, historical migration inputs and isolated candidates; paths migrated in CI, tools and docs |
| `post-build.sh` | 1 | .internal/engineering-docs/migrations/archive/legacy-3.4/ |
| `pre-build.sh` | 1 | .internal/engineering-docs/migrations/archive/legacy-3.4/ |
| `.internal/firmware/reference` | 1,697 | Read-only donor snapshots; no automatic build discovery; Linux 3.4 material is archive-only and excluded from porting |
| `.internal/firmware/dependencies/sources` | 40 | Source archives, license notices and source-specific lock files; all 40 blobs preserved with unchanged SHA |
| `.internal/firmware/dependencies/sources.lock.json` | 1 | Canonical source provenance manifest under the firmware dependency area |
| `.internal/firmware/third_party` | 265 | Vendored components with original notices; source snapshots kept in their internal location |
| `.internal/firmware/toolchains` | 2 | Source-build compiler recipe/config, now grouped with firmware dependencies |
| `tools` | 3,025 | Stable command paths used by workflows, recipes and tests; reusable engine modules are extracted under `.internal/build-engine/`; broad relocation is deferred until wrapper and workflow replay is complete |

The root now contains only six directories (`.agents`, `.github`, `.internal`, `builder`, `docs`, `tools`) and four files (`README.md`, `AGENTS.md`, `.gitignore`, `.gitattributes`). `builder`, `docs` and `tools` remain visible because they are active entry points or stable paths consumed by workflows and documentation; moving them requires a separate complete path-compatibility audit.

Other legacy paths stay in place during this stage. The catalog reads
the current bundle and recipient registries. It does not duplicate their
selectors. The root README links directly to the current project status.

## Builder workflow

The new manual entry point validates the model and profile against the
catalog, calls the existing recipe and verifies its package receipt before
creating a Builder ZIP. Recipient boards select the profile before
compilation. WR1200JS also selects its build matrix before compilation.
The manifest records the Builder and toolchain versions, firmware revision,
selected images and verified hashes. Local validation used WR1200JS #61 and
Newifi D1 #47 artifacts plus negative receipt fixtures.

The [manual board configuration contract](../../../docs/BUILD-SYSTEM.md#manually-edited-board-configurations)
is part of Builder acceptance. The maintained-default parity check currently
rejects user service changes before a custom recipient image can be built.
Config-driven validation and image-level acceptance for that path remain open.

## Package engine extraction

| Previous location | Current location |
| --- | --- |
| `builder/commands/package.py` verification and ZIP assembly | `.internal/build-engine/package/verified_profiles.py` |
| `builder/commands/package.py` command line | Same entry point, used by Actions and local calls |

The wrapper resolves the engine from the repository root. The firmware
recipes and their output formats remain unchanged.

## Board catalog adapter

The registry adapter now lives in `.internal/firmware/boards/board_catalog.py`.
The input admission registry has a versioned contract in
`builder/schemas/board-registry-v1.schema.json`; the generated `describe`
record keeps the separate `builder/schemas/board-v1.schema.json`. Required
Repository checks validate the input registry and reject invalid fixtures.
The root `.internal/firmware/boards/boards.json` provides admission, configuration paths, bundle
metadata and recipient recipes. Recipient recipe data lives in the same
entry as its Builder board ID. The compatibility reader still returns
product-keyed records for firmware tooling. Public names, firmware
product keys and image model strings can differ, for example
`mi-4` / `MI-4` / `Xiaomi 4`. Artifact and recipe replay tests continue
to check the migration independently of hardware acceptance.

## GitHub repository identity

GitHub renamed the existing repository to `Andrzej1973/padavan-classic-builder`.
The repository ID remains `1403265582`. The updated SSH remote resolves
`main`, and the protected-branch rules and toolchain release assets
remain accessible. Active workflow guards, asset URLs, and their test
fixtures use the canonical name. Historical evidence retains its original
links.

## Landed stages and remaining verification

| Stage | Evidence | Remaining |
| --- | --- | --- |
| Product entry point | [PR #123](https://github.com/Andrzej1973/padavan-classic-builder/pull/123) generates both README tables from the active catalog. [PR #153](https://github.com/Andrzej1973/padavan-classic-builder/pull/153) collapses the root catalog; [PR #155](https://github.com/Andrzej1973/padavan-classic-builder/pull/155) tests that catalog regeneration preserves its details wrapper. | Verify a full Builder dispatch on current `main` for each recipe family. |
| Board model | [PR #127](https://github.com/Andrzej1973/padavan-classic-builder/pull/127) adds `describe`, schema validation and WR1200JS DTS checks. | Fill verified hardware details for remaining boards and migrate recipe readers without changing profile behavior. |
| Build engine | [PR #130](https://github.com/Andrzej1973/padavan-classic-builder/pull/130) moves all-board assembly behind the existing CLI. | Extract preparation and compilation in recipe order, then compare per-profile output and reports. |
| CI failures | [PR #108](https://github.com/Andrzej1973/padavan-classic-builder/pull/108) runs negative regressions in the required repository check. | Continue the dependency, license, CI and board audits. |
| Kernel and board validation | [Current firmware status](../../../docs/PROJECT-STATUS.md) records image and hardware evidence. | Verify remaining Linux 4.4.302 ports, MiniUPnPd and MT7610E BTM at the applicable evidence levels. |

The comprehensive [repository audit](../tasks/repository-audit.md) remains
open. Preserve the WR1200JS preparation order and board-specific profile
bindings in subsequent extractions.

## Recipient compilation engine

The recipient workflow runs the existing compile and image-check recipe
from `.internal/build-engine/compile/recipient.sh`. The previous
`tools/recipient/build.sh` command delegates to that script. The
recipe retains its command order and arguments. Host and source checks
cover this extraction. Target and image evidence for the moved entry
point requires a firmware run.

## Recipient preparation and verification

The shared recipient executor now lives in
`.internal/build-engine/prepare/recipient_recipe.py`. The previous
`tools/recipient/replay.py` command delegates to it. The WR1200JS workflow
still defines the ordered recipe. The preparation plan for every recipient
was compared before and after the move and matched byte for byte.

## PBR-M1 Breed reference files

The reference binary and its recovery notes now live under
`.internal/firmware/bootloaders/breed/`. The former root-level redirect was removed after active documentation links
were updated to this canonical location. Firmware recovery links continue to use
the existing `breed-mt7621-pbr-m1-r1337` tag, and the moved binary retains
its recorded SHA-256.

## Builder image and package verification

| Recipe | Builder run and source revision | Verified download |
| --- | --- | --- |
| WR1200JS Standard | [52385999099](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52385999099), `f8bd1bed3341e942e276341567f9347c799aa4c2` | `WR1200JS-Classic-Standard-build12.zip`, SHA-256 `91a7f7eeb02e97c1a78fc2039dc019b99d571410182008fdc51e132b3d2409eb` |
| Mi Mini Standard | [52381809741](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52381809741), `ee086c5a31c7b0000ae7454aa004fa7cd5da9309` | `MI-MINI-Classic-Standard-build11.zip`, SHA-256 `b7d8bcf87f222d9eea0a8ff933d7c382daf0f1c4fa1c55398f857d9c005f1505` |

Both downloaded ZIPs passed manifest revision and checksum verification and
contained a TRX, build configuration and instructions. The WR1200JS TRX
SHA-256 was `abb9a178df53b8f0d0ad581316ece52c4cadde6dbe51988d11b70891e53aad7b`.
The Mi Mini TRX SHA-256 was
`fe4d34f27ab472fe23a8b17735b0a37e668d26a3236e1a194f493eb148478a58`.
These results cover the two Standard packages and their exact revisions.
Hardware acceptance remains separate.

[PR #175](https://github.com/Andrzej1973/padavan-classic-builder/pull/175)
landed at `33d4f603c70c80af561f4d9d733cac16807f8ec1`. Its Builder ZIP
keeps the TRX, build configuration, guides, notices, manifest and checksums.
Build reports and kernel configurations remain in the recipe artifacts.
[WR1200JS All run 52451238695](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52451238695)
completed successfully for all three profiles at that revision. The
downloaded `WR1200JS-Classic-All-build13.zip` had SHA-256
`a799d64d457409ec3c1af63deeaf4bd5e9266dc077aeae3519a268ecac6f3f10`.
All 27 listed hashes matched. Each profile included its TRX, build
configuration and instructions. The ZIP also contained both ra2 guides and
component notices.

[PR #181](https://github.com/Andrzej1973/padavan-classic-builder/pull/181)
binds downloaded per-board ZIPs to the selected revision, archive name and
SHA-256 in the recipe receipt. The regression check covers all three fields.
[Incremental bundle run 52472835457](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52472835457)
completed successfully at `707abd95da56b066cae51cb796486ce13052b90a`.
The downloaded manifest records 15 rebuilt board packages, all at the
workflow revision, with 45 files across the board entries. This run covers
the receipt gate for freshly built packages. It does not exercise reuse
of a package from a previous run.

[Incremental bundle run 52485500184](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52485500184)
completed on `75909bcf7516cc11fd8d52719be6ac21ba10f846`. The aggregate job
reported reuse receipts for all 15 boards from run 52472835457 at
`707abd95da56b066cae51cb796486ce13052b90a`. The board build jobs were skipped
and the workflow uploaded a `router-firmware-bundle` artifact. This covers
a run that reuses every board package. A run combining rebuilt and reused
packages still needs separate evidence.
