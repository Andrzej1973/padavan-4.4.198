# Pinned MIPS SSP toolchain

All firmware workflows use one checksum-pinned MIPSel compiler with stack
protection support. The current owned release is
[toolchain-source-ssp-v2](https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/toolchain-source-ssp-v2).

## Current artifact

- GCC 10.5.0, uClibc 1.0.48 and Linux 4.4.198 headers
- Generator revision eea8c55bac381eb0b8a8ddbf61e8830f5c7d6c67
- Source run [53348899136](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/53348899136)
- Compiler archive SHA-256 380c54685f82c7956d076712dac716885cbe7ceb1ab48b6d55c8d80e088e9f44
- Result report SHA-256 dd5acaa94ac51fdce2427a36c74cbad34c06ae245b039e42f93e467c3267e8e3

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
