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
| `CHANGELOG.md` | 1 | Keep root changelog |
| `CONTRIBUTING.md` | 1 | Keep contributor entry point |
| `README.md` | 1 | Keep product entry point |
| `boards.json` | 1 | .internal/firmware/boards/ via an adapter |
| `bootloaders` | 2 | .internal/firmware/bootloaders/ |
| `configs` | 4 | .internal/firmware/dependencies/ and toolchains/ after path audit |
| `configs.build` | 15 | .internal/firmware/boards/ after config-loader compatibility tests |
| `docs` | 835 | .internal/engineering-docs/ by topic, with link compatibility |
| `overlay` | 297 | .internal/firmware/overlay/ after recipe path replay |
| `post-build.sh` | 1 | .internal/build-engine/package/ with root wrapper if needed |
| `pre-build.sh` | 1 | .internal/build-engine/prepare/ with root wrapper if needed |
| `reference` | 1692 | .internal/firmware/boards/ reference evidence; historical material excluded from active input |
| `sources` | 40 | .internal/firmware/dependencies/ after archive consumers migrate |
| `sources.lock.json` | 1 | .internal/firmware/dependencies/ with compatibility accessor |
| `third_party` | 265 | .internal/firmware/third_party/ |
| `toolchains` | 2 | .internal/firmware/toolchains/ |
| `tools` | 3013 | .internal/build-engine/ and .internal/tests/ by responsibility |

All existing paths stay in place during this stage. The catalog reads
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

| Previous location | Current location |
| --- | --- |
| `builder/commands/package.py` verification and ZIP assembly | `.internal/build-engine/package/verified_profiles.py` |
| `builder/commands/package.py` command line | Same entry point, used by Actions and local calls |

The wrapper resolves the engine from the repository root. The firmware
recipes and their output formats remain unchanged.

## Board catalog adapter

The registry adapter now lives in `.internal/firmware/boards/board_catalog.py`.
The existing CLI, JSON fields and Markdown output remain compatible. The root
and recipient registries still drive recipes. Hardware metadata and schema
migration remain open.

## GitHub repository identity

GitHub renamed the existing repository to `Andrzej1973/padavan-classic-builder`.
The repository ID remains `1403265582`. The updated SSH remote resolves
`main`, and the protected-branch rules and toolchain release assets
remain accessible. Active workflow guards, asset URLs, and their test
fixtures use the canonical name. Historical evidence retains its original
links.

## Next stages

1. Trace live repository-name references, especially assets, action API
   requests and policy fixtures. Verify the default workflow and pinned
   toolchain fetch after changing the GitHub identity.
2. Connect the public Builder workflow to the existing compile and
   package recipes. Keep the existing workflows callable until the
   outputs, manifests and failure behavior match.
3. Move internal paths by responsibility once each consumer has an adapter.
   Preserve the WR1200JS preparation order and recheck all board bindings.
4. Continue [the repository audit](../tasks/repository-audit.md).
   Record the exact revisions for image and hardware evidence separately.
