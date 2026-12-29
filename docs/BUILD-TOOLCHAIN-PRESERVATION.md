# Current owned MIPS toolchain

The firmware project owns one current MIPSel toolchain release with stack
protection support.

[Download toolchain-source-ssp-v1](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/toolchain-source-ssp-v1)

- GCC 10.5.0, uClibc 1.0.48 and Linux 4.4.198 headers
- Compiler SHA-256 96aef96e44acadb0e84a11acdbd164f4a5b2f3803310a70431642d31f2850b1f
- Generator revision b029270fd2c2e0eb00b770d34b4237ab76037cc4
- Source run [50747389422](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50747389422)

Firmware workflows use the same release and checksum-verified installer.
They retain compiler cache entries by board, SDK, profile and toolchain
manifest. Each image report records the compiler digest and build revision.

The older byte-preserved compiler releases have been retired. Their source
records and evidence remain in Git history. Operational manifests and active
documentation point to the current SSP release.

Component source archives and their license files are included in the current
toolchain release. The project's component-by-component distribution review
remains documented in .internal/firmware/dependencies/sources.lock.json.
