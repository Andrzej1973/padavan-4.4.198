# Build U-Boot

For every option that replaces the factory bootloader, build our own
`uboot.bin` from pinned, reviewable sources through the U-Boot Builder.
Keep third-party binaries as reference samples. Record the board revision,
flash and DRAM configuration, source revision, toolchain and SHA-256.
Verify the image format, writable flash bounds, protected regions and
recovery route before offering an installation image. If the option uses
ASUS Firmware Restoration, verify that protocol against the actual built
loader and matching firmware image.

Open [Build U-Boot](../.github/workflows/build-u-boot.yml), choose **Run workflow**
and enter the board recipe ID and SPI flash capacity (4, 8, 16 or 32 MiB).
A matching recipe file must exist, such as `k2p-a1-a2-16mib.json`. Unsupported
pairings fail before fetching the source. A RAM modification needs its own
recipe ID with a reviewed DRAM configuration. A successful run uploads an experimental binary,
effective configuration, license, manifest and checksums as an Actions artifact.
The manifest records the compiler and linker used by the Ubuntu runner. The
runner packages are resolved at build time.

| Recipe ID | Board | Status |
| --- | --- | --- |
| `k2p-a1-a2` | Phicomm K2P A1/A2, 16 MiB SPI NOR | Source build and artifact checks passed in [run 3](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52944362345). Hardware validation is pending. |

K2P run 3 used Builder revision `e68fc1802be1c3acb7e6e24d8c45c927568cae31`
with GCC 12.4.0, GNU ld 2.42 and `-fgnu89-inline` for the vendor headers.
The `uboot.bin` is 89,108 bytes within the 196,608-byte loader budget.
Its SHA-256 is `632da8a86da3d9ba8fa39ed37468f0623c8977f37f956576cf0d5e507281cbef`.
All four entries in the artifact checksum file were verified after download.

Bootloader recipes live in the [U-Boot recipe directory](../.internal/firmware/bootloaders/uboot/).
Add a recipe only after verifying the exact board revision, source and license,
flash and DRAM, expected output format, protected ranges and recovery route.
Use the board's own source config and add a separate build adapter when it needs
a different toolchain or Makefile interface.

The official [TP-Link TL-WR840N v4 GPL archive](https://static.tp-link.com/resources/gpl/TL-WR840N_V4_GPL.tar.gz)
(226,711,205 bytes; SHA-256
`b2542a0e1ac4c10357e924b5b8029d1c38ea3fafb728b747b45f03998cdcf8ba`)
contains the vendor U-Boot tree and `WR840NV4_config`. This identifies the
source/config pair; it does not yet make a usable recipe. The config omits the
8 MiB flash flag and Config/Factory sizes, and the default `erase linux`
calculation reaches the end of the chip, crossing the retail protected tail.
The current Builder also expects a pinned Git source/config blob rather than
this vendor archive. Do not add a recipe until the archive source adapter is
pinned and the board-specific patch and every flash-write range are reviewed.
The output must remain a candidate artifact until recovery and hardware checks
are complete.

This workflow checks machine format and size against the declared loader
partition. It does not install a bootloader, change firmware packaging, or
certify any candidate for hardware. Validate initialization, flash commands
and recovery on the exact hardware before using an output for installation.

## Optional MT7628 emulator test

[newluhux/qemu-hui at e4647b7](https://github.com/newluhux/qemu-hui/tree/e4647b7f857dab832ba0682dbffadf318aea11ac)
provides [QEMU patches and their license](https://github.com/newluhux/qemu-hui/blob/e4647b7f857dab832ba0682dbffadf318aea11ac/LICENSE)
for the `mt7628_evb` reference machine. Its documented MIPS little-endian
target supports an emulated UART and SPI flash boot. Use it as a candidate for
a separate, optional boot smoke test.

1. Find a compatible upstream QEMU revision, pin it alongside the patch-set
   commit, and verify that the patches apply and QEMU builds.
2. Start with the TL-WR840N v6.2 candidate for 16 MiB flash and 32 MiB RAM.
   Verify the machine's RAM, SPI model and bootloader placement before running.
   Use a disposable raw flash image. The patch set includes a W25Q128 flash
   model. For 4 and 8 MiB candidates, verify matching flash geometry separately.
3. Set a boot timeout and retain the UART log with the source revisions and
   candidate checksum. Use the expected U-Boot banner and prompt as smoke-test
   criteria. Validate real GPIO, DRAM initialization, flash operations and
   recovery separately on the exact router.

This reference has not been run with the Builder's bootloader candidates.
