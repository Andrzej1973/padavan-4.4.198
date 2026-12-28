# Padavan Classic Builder migration

## First priority: Xiaomi Mi Router 4C

Complete the [Xiaomi Mi Router 4C port](../../../docs/MI-4C-PORT.md) on
Linux 4.4.302 before resuming the other modernization tasks. Use the
verified MT7628AN device tree and MT7620-family Ethernet work as the
starting point. Integrate and verify the 2.4 GHz radio, Classic services
and the loader-compatible image. Build and verify firmware in GitHub Actions and retain outputs as Actions
artifacts. Firmware GitHub Releases are outside
this task.

The technical audit of the 41 additional vipshmily profiles remains the
final modernization stage.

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
| `CHANGELOG.md` | 1 | Keep root changelog |
| `CONTRIBUTING.md` | 1 | Keep contributor entry point |
| `README.md` | 1 | Keep product entry point |
| `boards.json` | 1 | .internal/firmware/boards/ via an adapter |
| `bootloaders` | 2 | .internal/firmware/bootloaders/ |
| `configs` | 4 | .internal/firmware/dependencies/ and toolchains/ after path audit |
| `configs.build` | 15 | .internal/firmware/boards/ after config-loader compatibility tests |
| `docs` | 835 | .internal/engineering-docs/ by topic, with link compatibility |
| `overlay` | 297 | .internal/firmware/overlay/ after recipe path replay |
| `post-build.sh` | 1 | .internal/engineering-docs/migrations/archive/legacy-3.4/ |
| `pre-build.sh` | 1 | .internal/engineering-docs/migrations/archive/legacy-3.4/ |
| `reference` | 1692 | .internal/firmware/boards/ reference evidence; historical material excluded from active input |
| `sources` | 40 | .internal/firmware/dependencies/ after archive consumers migrate |
| `sources.lock.json` | 1 | .internal/firmware/dependencies/ with compatibility accessor |
| `third_party` | 265 | .internal/firmware/third_party/ |
| `toolchains` | 2 | .internal/firmware/toolchains/ |
| `tools` | 3013 | .internal/build-engine/ and .internal/tests/ by responsibility |

Other legacy paths stay in place during this stage. The catalog reads
the current bundle and recipient registries. It does not duplicate their
selectors. Root project status links to the current engineering status.

## Builder workflow

The new manual entry point validates the model and profile against the
catalog, calls the existing recipe and verifies its package receipt before
creating a Builder ZIP. Recipient boards select the profile before
compilation. WR1200JS also selects its build matrix before compilation.
The manifest records the Builder and toolchain versions, firmware revision,
selected images and verified hashes. Local validation used WR1200JS #61 and
Newifi D1 #47 artifacts plus negative receipt fixtures.

## Package engine extraction

The control builds on `main` revision
`5c0d76485c256dabd0cb0f32a8cf069205ad3cd1` passed both recipe families.
[WR1200JS Standard](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52252213851)
produced the `padavan-classic-builder-wr1200js-Standard` artifact.
[Mi Mini All](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52252214398)
built Standard and SQM and produced `padavan-classic-builder-mi-mini-All`.
Both downloaded ZIPs passed ZIP integrity checks. Every file listed in
`SHA256SUMS` matched (17 entries for WR1200JS, 39 for Mi Mini). The ZIPs
contained the expected TRX profiles, manifests and guides. These runs
verify Builder delivery for the selected profiles at that revision.

| Previous location | Current location |
| --- | --- |
| `builder/commands/package.py` verification and ZIP assembly | `.internal/build-engine/package/verified_profiles.py` |
| `builder/commands/package.py` command line | Same entry point, used by Actions and local calls |

The wrapper resolves the engine from the repository root. The firmware
recipes and their output formats remain unchanged.

## Board catalog adapter

The registry adapter now lives in `.internal/firmware/boards/board_catalog.py`.
The existing CLI, JSON fields and Markdown output remain compatible. The root
and recipient registries still drive recipes. All 15 active boards expose
flash type, capacity, firmware limit and 2.4 GHz radio through `describe`.
The catalog check rejects incomplete flash records, firmware limits that
exceed flash capacity and missing 2.4 GHz radio descriptions. Migration
of recipe readers and per-board cross-checks against DTS and build
outputs remain open.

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
| Product entry point | [PR #123](https://github.com/Andrzej1973/padavan-classic-builder/pull/123) generates both README tables from the active catalog. | Verify a full Builder dispatch on current `main` for each recipe family. |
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
## Re-inventory before the remaining migration

- Remote `main` was verified at `8158fdac3a961e6906876a8823fbedf000c42a8a`.
  The remote had 114 branch refs and 22 tag refs at this checkpoint.
- The [Mi Router 4C branch](https://github.com/Andrzej1973/padavan-classic-builder/tree/feat/mi-4c-mt7628-linux-44302)
  matched local HEAD at `5bddc4d323f81d3efe69f6f103e8d2acb796407e`.
  The checkout had no tracked modifications. Existing untracked work was retained.
- Open PRs were #148, #109, #107, #104, #103, #102, #87, #84 and #58.
  PR #148 contains the repository rules update. Issues #113 and #80 were open.
- The Builder and extracted engine are in `builder/` and `.internal/`.
  The overlay, tool entry points, board registries, build profiles, source
  lock, archives, bootloaders and historical references remain at their
  current paths pending consumer and equivalence checks.
- [4C backport CI](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52271297592)
  passed at the recorded 4C revision. The next radio step is linking MT7628
  against those wireless modules from the same kernel build. Image
  admission still requires a complete firmware build and verification.

## Builder architecture verification

The workflow validates the Model ID and profile through the same catalog
adapter that generates both README tables. The adapter joins build
admission in `boards.json` with recipient recipe metadata by board ID.
The config path appears in the root catalog and is derived again by
the recipient registry. WR1200JS profiles and kernel version are also
declared in the adapter. These are migration boundaries to reconcile
against the established recipe inputs before changing their consumers.

Every active recipient already pins Linux 4.4.302. The recipient
registry now rejects a missing kernel version instead of silently
defaulting to the previous kernel. The supported board and profile
selections are preserved.
