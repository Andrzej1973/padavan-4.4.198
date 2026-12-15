# Donor repository audits

Record each supplied repository at an exact revision, distinguish source flags from compiled/runtime evidence, and preserve selected original board files with checksums. Reference imports must not automatically enable firmware builds.

- [soulherats/wr1200js_router](SOULHERATS-WR1200JS.md): Linux 3.4.113 donor; MT7603 k/v/WPA3 configuration candidate; no newer toolchain established.

- [RikudouPatrickstar/padavan-fusion](PADAVAN-FUSION.md): Linux 3.4.113; actual roaming UI/backend/profile candidate, driver and default constraints; no newer toolchain established.

- [yummy026/padavan4.4-2](YUMMY026-PADAVAN44-2.md): Linux 4.4.198; GCC 13/libc and package-build candidates, offline and ABI constraints.

- [tsl0922/padavan](TSL0922-PADAVAN.md): Linux 4.4.198, GCC 13 and structured package/ttyd/SmartDNS integration references.

- [lekswrt Padavan / Prometheus](LEKSWRT-PROMETHEUS-2026-10-27.md): interactive build-workflow and historical skins; WSL and offline-build limitations, deferred adoption gate.

## Current use

The former consolidated adoption queue has been retired. Per-repository source
findings and decision limits remain in the linked audit records above. Evaluate
any future candidate against the current [Padavan NG transformation plan](../PADAVAN-NG-TRANSFORMATION-PLAN.md),
board capability, exact source revision and license, with integration, image
and runtime evidence at the appropriate level. These audits do not authorize
automatic source transfer, production toolchain/libc migration or another board build.
