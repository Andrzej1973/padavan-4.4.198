# Current owned MIPS toolchain

The firmware project owns one current MIPSel toolchain release with stack
protection support.

[Download toolchain-source-ssp-v2](https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/toolchain-source-ssp-v2)

- GCC 10.5.0, uClibc 1.0.48 and Linux 4.4.198 headers
- Compiler SHA-256 380c54685f82c7956d076712dac716885cbe7ceb1ab48b6d55c8d80e088e9f44
- Generator revision eea8c55bac381eb0b8a8ddbf61e8830f5c7d6c67
- Source run [53348899136](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/53348899136)

Firmware workflows use the same release and checksum-verified installer.
They retain compiler cache entries by board, SDK, profile and toolchain
manifest. Each image report records the compiler digest and build revision.

The older byte-preserved compiler releases have been retired. Their source
records and evidence remain in Git history. Operational manifests and active
documentation point to the current SSP release.

Component source archives and their license files are included in the current
toolchain release. The project's component-by-component distribution review
remains documented in .internal/firmware/dependencies/sources.lock.json.
