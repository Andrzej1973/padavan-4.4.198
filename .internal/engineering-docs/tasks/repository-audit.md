# Repository audit follow-up

| Priority | Work and evidence | Open checks |
| --- | --- | --- |
| P1 CI and security | [PR #101](https://github.com/Andrzej1973/padavan-4.4.198/pull/101) fixed config-read error handling. [PR #108](https://github.com/Andrzej1973/padavan-4.4.198/pull/108) adds required regressions. [Dependency evidence](../../../docs/evidence/DEPENDENCY-AUDIT-P1.md). | Remaining negative checks, dependency CVEs, licenses, version pins, and archive hashes. |
| P2 Board migration | [Kernel port evidence](../../../overlay/padavan-4.4/ports/linux-4.4.302/README.md). [MiniUPnPd host integration](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/52145703174). [SNR MT7610E WNM image run](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/52015673959). | Board-by-board drivers, USB, NAND/SPI, DTB, TRX limits, loader compatibility, router MiniUPnPd and physical BTM evidence. |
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
succeeded. Issue #80 is still the only open upstream notification and
requires no change to the WR1200JS or recipient recipes.

The older open proposals remain relevant to the audit. PRs #84, #107 and
#109 hold hardware or runtime evidence. PRs #103 and #104 change USB
capabilities and need per-profile image checks. PR #87 changes service
behavior and needs targeted tests. PR #102 extends release notice
validation. Draft PR #58 overlaps the Builder ZIP work and needs a
per-deliverable comparison before it can be closed or superseded.

## Tracked source archives

At `ff9ba7f0f55ecf76e37b4e812c69d660031cd709`, all 33 tracked files in
`sources/archives/` matched their SHA-256 in `sources.lock.json`. This
includes the preserved DoH donor archive, which uses the `owned_copy`
field. Its archived MIT notice matches the separately preserved copy
byte for byte. Registered notices for 31 other archives were present and
non-empty. The vlmcsd notice inventory remains outside the check by owner
decision. This is source archive evidence. Effective image versions,
distribution notice coverage and the CVE review require separate evidence.
