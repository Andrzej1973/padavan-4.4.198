# Router build profiles

The [shared firmware bundle](../../../../.github/workflows/router-firmware-bundle.yml)
calls the board recipes admitted in [`boards.json`](../boards.json).
[Build selected router firmware](../../../../.github/workflows/build-multiple-boards.yml)
dispatches a single WR1200JS profile.

- [`wr1200js.config`](wr1200js.config) is the Standard base for WR1200JS.
- [`mi-mini.config`](mi-mini.config) is the Standard base for Xiaomi Mi Mini (R1CM).
- [`mi-4.config`](mi-4.config) is the Standard base for the R4 three-profile
  recipe.
- [`rt-n56u.config`](rt-n56u.config) is the only profile, Standard, for ASUS
  RT-N56U A1. Its 8 MiB flash holds a [reduced set of services](../../../../docs/RT-N56U-A1-PORT.md).
- [`mi-4c.config`](mi-4c.config) is the Standard base for Xiaomi Mi Router 4C, a
  board with one 2.4 GHz radio and no USB.
- [`archer-c20-v4.config`](archer-c20-v4.config) and
  [`archer-c20-v4-performance.config`](archer-c20-v4-performance.config)
  are the Standard (size) and Performance (speed) Builder profiles for
  [TP-Link Archer C20 v4](../../../../docs/ARCHER-C20-V4-PORT.md), with 8 MiB flash
  and TP-Link v3 update/recovery images.
- [`tl-wr840n-v4.config`](tl-wr840n-v4.config) and
  [`tl-wr840n-v4-performance.config`](tl-wr840n-v4-performance.config) are the same
  two profiles for [TP-Link TL-WR840N v4](../../../../docs/TL-WR840N-V4-PORT.md),
  a board with one 2.4 GHz radio.
- [Donor configurations](../../reference/boards) provide comparison inputs. The Mi Mini source profile in [reference/](reference/mi-mini.source.config) is comparison-only.
  [Potential firmware recipients](../../../../docs/POTENTIAL-FIRMWARE-RECIPIENTS.md)
  tracks boards awaiting dedicated ports.

The requested WR1200JS firmware options live in [`wr1200js.config`](wr1200js.config).
Board-specific hardware and kernel settings live in the
[WR1200JS SDK overlay](../../overlay/padavan-4.4/trunk/configs/boards/WR1200JS/).
The runner assembles both inputs into the SDK. See the
[repository map](../../../../docs/REPOSITORY-STRUCTURE.md#build-entry-points) for the
source lock and the workflow that consumes these inputs.

A config file alone does not establish board support. Each new board requires
its hardware port, build recipe and image verification before admission.
See [build system](../../../../docs/BUILD-SYSTEM.md).
