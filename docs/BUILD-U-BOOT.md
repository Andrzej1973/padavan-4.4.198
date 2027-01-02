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
| `wr840n-v4` | TP-Link TL-WR840N v4 retail, 8 MiB SPI NOR | Pinned OEM archive, both `WR840NV4` configuration files and a flash-protection patch. Compiled locally with the compiler version of the workflow. CI compilation and hardware validation are pending. |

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

The WR840N v4 recipe verifies the SHA-256 and size of the complete TP-Link GPL
archive and extracts only the pinned U-Boot subtree. The `.config` and
`autoconf.h` in that subtree belong to the Archer C50 v3. Make reads the first
and the C code the second, so the recipe replaces both with the verified
`WR840NV4_config` and `WR840NV4_autoconf_h`. Replacing only `.config` still
compiles, but gives C code for the other model.

The [board patch](../.internal/firmware/bootloaders/uboot/wr840n-v4-8mib.patch)
limits every SPI erase and write to `[0x020000, 0x7c0000)`. Reset recovery
checks the length, board ID and MD5 of the received file before it erases, and
compares the flash afterwards. The Builder verifies the hash of the patch,
applies it without fuzz and refuses a binary that lacks the recovery checks or
still contains the unchecked recovery command. The loader cannot replace
itself over this path. The result is an experimental candidate. It does not
establish safe installation, recovery or flash behavior on a router.

The official [TP-Link TL-WR840N v4 GPL archive](https://static.tp-link.com/resources/gpl/TL-WR840N_V4_GPL.tar.gz)
(226,711,205 bytes; SHA-256
`b2542a0e1ac4c10357e924b5b8029d1c38ea3fafb728b747b45f03998cdcf8ba`)
contains the vendor U-Boot tree and the WR840N v4 configuration. Unpatched, the
configuration omits the 8 MiB flash flag and the Config/Factory sizes, and the
default `erase linux` calculation reaches the end of the chip, crossing the
retail protected tail. Do not build this source without the board patch.
The output must remain a candidate artifact until recovery and hardware checks
are complete.

This workflow checks machine format and size against the declared loader
partition. It does not install a bootloader, change firmware packaging, or
certify any candidate for hardware. Validate initialization, flash commands
and recovery on the exact hardware before using an output for installation.

## Community references for MT7628 loaders

- [BoBaH_13's U-Boot builder notes](https://4pda.to/forum/index.php?showtopic=786959&view=findpost&p=129848214)
  describe a TP-Link GPL-based source kit with extra build tools and
  instructions. The historical notes show a 32-bit Linux environment,
  `libncurses-dev` for `make menuconfig`, `zlib1g-dev` and separate
  legacy toolchain choices. They list configurations for several TP-Link
  revisions, including Archer C20 v4 and TL-WR840N v4 and v6.2. The author
  reports that the old archive is no longer available. Use the linked
  notes for reference and the pinned vendor source above for WR840N v4.
  A model name in the historical list does not establish a build or
  recovery result.
- [Ser9ei/u-boot_mtk at `01ff1b56`](https://github.com/Ser9ei/u-boot_mtk/tree/01ff1b56af76acbd761be53ac8318495b8b2f3dd)
  is a MediaTek SDK 5.0.1.0 derivative. Its [build notes](https://github.com/Ser9ei/u-boot_mtk/blob/01ff1b56af76acbd761be53ac8318495b8b2f3dd/README.md)
  describe legacy GCC 3.4.2 for MT7628 and `uboot.bin` ROM output for SPI
  NOR. Its recovery interface separates firmware, Factory and loader
  operations. The [TP-Link profile directory](https://github.com/Ser9ei/u-boot_mtk/tree/01ff1b56af76acbd761be53ac8318495b8b2f3dd/profiles/TP-LINK)
  contains a WR840N **v6** profile for **16 MiB SPI and 64 MiB RAM**.
  WR840N v4 and Archer C20 v4 require their own configurations and
  verified flash, DRAM, Ethernet, button and recovery contracts. The
  tree carries [its U-Boot COPYING file](https://github.com/Ser9ei/u-boot_mtk/blob/01ff1b56af76acbd761be53ac8318495b8b2f3dd/uboot-5.x.x.x/COPYING);
  third-party toolchain and individual source terms still require review
  before integration.

For future recipes, keep the 4, 8 and 16 MiB flash variants distinct and
bind each to its actual DRAM configuration. Verify flash-chip detection,
partition limits and recovery erase bounds for the exact board. Keep the
first software checks and UART evidence separate from hardware acceptance.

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
