# Repository audit follow-up

| Priority | Work and evidence | Open checks |
| --- | --- | --- |
| P1 CI and security | [PR #101](https://github.com/Andrzej1973/padavan-4.4.198/pull/101) fixed config-read error handling. [PR #108](https://github.com/Andrzej1973/padavan-4.4.198/pull/108) adds required regressions. [Dependency evidence](../../../docs/evidence/DEPENDENCY-AUDIT-P1.md). | Remaining negative checks, dependency CVEs, licenses, version pins, and archive hashes. |
| P2 Board migration | [Kernel port evidence](../../../overlay/padavan-4.4/ports/linux-4.4.302/README.md). [MiniUPnPd host integration](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/52145703174). [SNR MT7610E WNM image run](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/52015673959). | Board-by-board drivers, USB, NAND/SPI, DTB, TRX limits, loader compatibility, router MiniUPnPd and physical BTM evidence. |
| P2 Repository protection | The current ruleset requires PRs, resolved conversations and an up-to-date Repository checks job, and prohibits force-pushes and deletion on main. | Review workflow permissions, merge reliability and current ruleset after migration. |
| P3 Documentation | [Build 60/61 documentation PR](https://github.com/Andrzej1973/padavan-4.4.198/pull/109). [Inventory and path map](../migrations/BUILDER-MIGRATION-STATUS.md). | Synchronize README, CHANGELOG and project status. Review stale refs and PRs while preserving history and unfinished work. |
