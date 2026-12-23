# Pinned MIPS SSP toolchain

All firmware workflows use one checksum-pinned MIPSel compiler with stack
protection support. The current owned release is
[toolchain-source-ssp-v1](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/toolchain-source-ssp-v1).

## Current artifact

- GCC 10.5.0, uClibc 1.0.48 and Linux 4.4.198 headers
- Generator revision b029270fd2c2e0eb00b770d34b4237ab76037cc4
- Source run [50747389422](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50747389422)
- Compiler archive SHA-256 96aef96e44acadb0e84a11acdbd164f4a5b2f3803310a70431642d31f2850b1f
- Result report SHA-256 06cfc5ba00ad0e6aaabb80713999c1b84ba360c366bc70ff33e4d3008711c323

The compiler has passed relocation, stack-protector runtime linkage, MIPS
linking and QEMU user-mode checks. Physical router behavior remains a separate
validation stage.

## Firmware workflow

Firmware jobs fetch the compiler archive and result report using immutable
GitHub asset IDs. They verify SHA-256 and recorded byte counts, confirm the
generator revision and SSP evidence, and install into an empty toolchain
directory. Every firmware build report records its toolchain variant and
archive digest.

WR1200JS Standard, SQM and IoT all use this release. ASUS, R4, SNR, Xiaomi
recipients, Mi Mini, Band Steering ABI and Zapret2 workflows use the same
installer and revision. The offline policy check rejects retired toolchain
lanes and asset references.

## Building a future compiler candidate

Run **Build owned MIPS SSP toolchain** from GitHub Actions. The job always
enables stack protection and validates the produced runtime before publication.
Publishing creates a new versioned prerelease with its source archives,
verification report and checksums. A new compiler becomes the firmware default
only after its result is reviewed and the pin is deliberately updated in the
manifest and installer.

Historical compiler build records remain as evidence. Current firmware
workflows do not select those older releases.
