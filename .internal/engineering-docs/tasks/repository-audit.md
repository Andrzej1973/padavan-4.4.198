# Repository audit follow-up

| Priority | Work and evidence | Open checks |
| --- | --- | --- |
| P1 CI and security | [PR #101](https://github.com/Andrzej1973/padavan-4.4.198/pull/101) fixed config-read error handling. [PR #108](https://github.com/Andrzej1973/padavan-4.4.198/pull/108) adds required regressions. [Dependency evidence](../../../docs/evidence/DEPENDENCY-AUDIT-P1.md). | Remaining negative checks, dependency CVEs, licenses, version pins, and archive hashes. |
| P2 Board migration | [Kernel port evidence](../../../.internal/firmware/overlay/padavan-4.4/ports/linux-4.4.302/README.md). [MiniUPnPd host integration](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/52145703174). [SNR MT7610E WNM image run](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/52015673959). | Board-by-board drivers, USB, NAND/SPI, DTB, TRX limits, loader compatibility, router MiniUPnPd and physical BTM evidence. |
| P2 Repository protection | The current ruleset requires PRs, resolved conversations and an up-to-date Repository checks job, and prohibits force-pushes and deletion on main. | Review workflow permissions, merge reliability and current ruleset after migration. |
| P3 Documentation | [Build 60/61 documentation PR](https://github.com/Andrzej1973/padavan-4.4.198/pull/109). [Inventory and path map](../migrations/BUILDER-MIGRATION-STATUS.md). | Synchronize README, CHANGELOG and project status. Review stale refs and PRs while preserving history and unfinished work. |


## Main rules and workflow write permissions

GitHub branch ruleset [30575733](https://github.com/Andrzej1973/padavan-classic-builder/rules/30575733)
requires an up-to-date `Repository checks` result, pull requests and
resolution of review threads. It blocks branch deletion and non-fast-forward
updates. It currently requires zero approving reviews. PR #123 passed the
required check and merged at `fd44135b809cca7f504131e1d8412bdacb44bc3a`.
GitHub still reports this ruleset active on `main`, with no bypass
actors and strict status checks. [PR #147](https://github.com/Andrzej1973/padavan-classic-builder/pull/147)
passed the required check and merged at `8158fdac3a961e6906876a8823fbedf000c42a8a`.

At that revision, the explicit workflow write permissions are:

| Workflow | Scope | Purpose |
| --- | --- | --- |
| `build-owned-toolchain.yml` | `contents: write` on the toolchain publication job | Publish the pinned compiler candidate archives |
| `nilabsent-updates.yml` | `issues: write` | Maintain upstream notifications |

The firmware Builder and bundle use read permissions and upload Actions
artifacts. The toolchain publication job is the only workflow calling
`gh release create`. The [latest upstream scan](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52161575123)
succeeded. [Issue #80](https://github.com/Andrzej1973/padavan-classic-builder/issues/80)
does not require changing the current Zapret2 libnfnetlink recipe.

## Builder governance recheck

The GitHub API confirmed the effective rules on `main` at
`da95e1dc715dd585c94ee46af2f8c6f02da5e6a6`: strict up-to-date
`Repository checks`, mandatory pull requests and resolved review threads,
blocked branch deletion and non-fast-forward updates. The approving-review
count is zero. Default Actions token permissions are read-only and
Actions cannot approve pull requests. The two explicit write grants
in the table above remain the only ones in that revision.

[Nilabsent scan 52238756970](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52238756970)
succeeded. At that earlier scan, Issue #80 was the only open
upstream notification and required no change to the WR1200JS or
recipient recipes.

At that earlier PR checkpoint, the following proposals remained
open. PRs #84, #107 and #109 hold hardware or runtime evidence.
PRs #103 and #104 change USB
capabilities and need per-profile image checks. PR #87 changes service
behavior and needs targeted tests. PR #102 extends release notice
validation. Draft PR #58 overlaps the Builder ZIP work and needs a
per-deliverable comparison before it can be closed or superseded.

## Tracked source archives

At `ff9ba7f0f55ecf76e37b4e812c69d660031cd709`, all 33 tracked files in
`sources/archives/` matched their SHA-256 in `.internal/firmware/dependencies/sources.lock.json`. This
includes the preserved DoH donor archive, which uses the `owned_copy`
field. Its archived MIT notice matches the separately preserved copy
byte for byte. Registered notices for 31 other archives were present and
non-empty. The vlmcsd notice inventory remains outside the check by owner
decision. This is source archive evidence. Effective image versions,
distribution notice coverage and the CVE review require separate evidence.

## Repository governance checkpoint

GitHub was checked on 2026-12-28 against `main` at
`18ad161daa294d2b32d850de0332950a59ab6a71`.

The `main` rules still require a pull request, resolved review threads and
an up-to-date `Repository checks` result. Branch deletion and non-fast-forward
updates remain prohibited. The required approving-review count is zero.
Repository Actions token permissions are read-only and pull-request approval
is disabled. Workflow write grants remain limited to `issues: write` for
`nilabsent-updates.yml` and `contents: write` in the toolchain publication job
of `build-owned-toolchain.yml`.

The latest [Nilabsent upstream scan](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52350564530)
completed successfully. Open issues at this checkpoint were #152 and #80 for
upstream update notifications, and #113 for the ASUS RT-N56U A1 port.

| Open PR | Checkpoint state | Check result |
| --- | --- | --- |
| [#153](https://github.com/Andrzej1973/padavan-classic-builder/pull/153) | Clean | Repository checks passed |
| [#109](https://github.com/Andrzej1973/padavan-classic-builder/pull/109) | Clean | Repository checks, lifecycle and nfqws2 build passed |
| [#104](https://github.com/Andrzej1973/padavan-classic-builder/pull/104) | Clean | Repository checks, verify and driver ABI inspection passed |
| [#103](https://github.com/Andrzej1973/padavan-classic-builder/pull/103) | Clean | Repository checks, verify, lifecycle, driver ABI and nfqws2 passed |
| [#107](https://github.com/Andrzej1973/padavan-classic-builder/pull/107) | Behind main | Its observed checks passed |
| [#102](https://github.com/Andrzej1973/padavan-classic-builder/pull/102) | Behind main | Repository checks were cancelled; verify and driver ABI passed |
| [#87](https://github.com/Andrzej1973/padavan-classic-builder/pull/87) | Behind main | Its observed checks passed |
| [#84](https://github.com/Andrzej1973/padavan-classic-builder/pull/84) | Behind main | Its observed checks passed |
| [#58](https://github.com/Andrzej1973/padavan-classic-builder/pull/58) | Draft, dirty | Navigation and driver ABI checks passed |

No branch rules, workflow permissions, pull requests or issues were changed
while collecting this checkpoint.

## Repository-only verification

At `main` revision `18ad161daa294d2b32d850de0332950a59ab6a71`, the
following host/source checks passed without compiling or changing firmware:

- `python3 -B builder/cli/catalog.py check-readme`
- `.internal/tests/check-builder-board-schema.py`: 15 records, schema and
  five negative cases
- `.internal/tests/check-builder-package.py`: profile selection, manifest,
  checksum and invalid receipt cases
- `tools/repository/audit.py --source-archives`: every tracked locked archive
  matched its recorded SHA-256
- `tools/repository/audit.py --navigation`: all checked documentation links
  resolved
- `tools/repository/check-bundle-archive.py`: valid inner TRX checksum passed;
  modified, missing and duplicate checksum cases were rejected
- `tools/repository/check-audit.py`: catalog admission, board drift, bundle
  dependency and build-number regressions passed
- `tools/repository/audit.py`: full local validation passed with no errors

This verification changes no board profile, device-tree, driver, image recipe,
firmware workflow or physical router state.

## Builder checkpoint after the older PR integration

At main revision `1f5073a7e660856044179f11d0cf145afeb843e4`, local
checks passed for locked source archives, documentation navigation,
487 tracked Markdown files, the 15 Builder records, 14 recipient recipe
bindings, pinned toolchain policy, package receipts and bundle validation.

| Area | Verified evidence | Still open |
| --- | --- | --- |
| Repository and CI | [PR #161](https://github.com/Andrzej1973/padavan-classic-builder/pull/161) adds document path checks. [PR #166](https://github.com/Andrzej1973/padavan-classic-builder/pull/166) scopes automatic Driver ABI runs. [PR #169](https://github.com/Andrzej1973/padavan-classic-builder/pull/169) integrates ten existing PRs and retains their commits. | The additional Driver ABI run [52377962147](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52377962147) was still running when this checkpoint was recorded. |
| Board catalog | [PR #162](https://github.com/Andrzej1973/padavan-classic-builder/pull/162) shares config paths. [PR #163](https://github.com/Andrzej1973/padavan-classic-builder/pull/163) checks recipe-to-board IDs. | [PR #173](https://github.com/Andrzej1973/padavan-classic-builder/pull/173) consolidates the recipes. Its local comparison covered all 36 recipient preparation plans. Merge and a fresh image run remain separate checks. |
| Package contract | [PR #170](https://github.com/Andrzej1973/padavan-classic-builder/pull/170) verifies configs and guides. [PR #171](https://github.com/Andrzej1973/padavan-classic-builder/pull/171) aligns recipient profile folders. [PR #172](https://github.com/Andrzej1973/padavan-classic-builder/pull/172) covers every ZIP payload file with SHA-256. | Real pre-existing artifacts for WR1200JS, Mi Mini and RT-N56U B1 passed package validation. Fresh cross-compiled images on the checkpoint SHA have yet to be verified. Draft #58 remains historical work with conflicts against the active packagers. |
| Port development | The Xiaomi 4C Breed preparation and download references are integrated in [PR #160](https://github.com/Andrzej1973/padavan-classic-builder/pull/160). | The full 4C image and physical acceptance remain outside the current repository-only work. The same separation applies to additional router ports. |

The latest [Nilabsent scan 52350564530](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52350564530)
completed successfully on 2026-12-28 at revision
`18ad161daa294d2b32d850de0332950a59ab6a71`. The catalog and packaging
changes at this checkpoint require no upstream firmware change.
