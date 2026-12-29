# Vendored firmware components

This directory contains pinned third-party source snapshots and supporting
network-filter dependencies used by explicitly selected tooling and firmware
preparation steps.

- `bol-van/zapret2/` is the preserved Zapret2 source snapshot.
- `bol-van/zapret2-source-manifest.json` records its upstream revision and
  per-file hashes. Its `modifications` name the files changed here; see
  [the source base](../../../docs/ZAPRET2-SOURCE-BASE.md).
- `netfilter/` contains the pinned support archives used by the Zapret2
  build helper.

Keep upstream license and notice files with the corresponding component.
Do not enable a component in a firmware image merely because its source is
present here; activation still requires an explicit recipe, configuration,
and image-level verification.
