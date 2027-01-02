# Linux 4.4.302 for Padavan Classic

The Builder registry selects Linux 4.4.302 for every enabled board. WR1200JS
uses `linux_update: true` in the three-image workflow; recipient boards declare
`"linux": "4.4.302"` in the canonical
[board registry](../../../../boards/boards.json). The table below is a review
snapshot of all 17 enabled Builder IDs and their recipe inputs.

The image header stores each version number in one byte, so 302 appears there as
46. The upgrade page compares the model, size and checksums, not this number.
The file name and the firmware version page show 4.4.302.

Linux 4.4.302 is the last 4.4 release of kernel.org (3 February 2022).
`update.patch.xz` is the difference between the pinned SDK kernel (4.4.198 with
vendor and Android changes) and its three-way merge with 4.4.302. The merge base
is the unmodified 4.4.198. [The preparation script](../../../../../../tools/prepare-linux-4.4.302.py)
checks the SHA-256 and applies the patch to the untouched SDK checkout.

Left as in the SDK: `Documentation/` and `arch/` other than MIPS, `drivers/android`,
`drivers/rtc/rtc-mt6397.c` and `include/linux/arm-smccc.h`. These routers do not
build them. The MediaTek MT7603E and MT7612E drivers and the `raeth` Ethernet
driver are unchanged by the merge.

## Recipient validation

The table records recipe inputs. The firmware image ceiling is in bytes. Actual size,
SHA-256 and module vermagic must come from each candidate build.

| Builder ID | Product | SoC | Flash | USB ports | Firmware ceiling (bytes) | Kernel |
|---|---|---|---:|---:|---:|---|
| `wr1200js` | YOUHUA WR1200JS | MT7621 | SPI NOR, 16 MiB | 1 | 16,187,392 | 4.4.302 |
| `mi-mini` | MI-MINI | MT7620 | SPI NOR, 16 MiB | 1 | 16,187,392 | 4.4.302 |
| `mi-4` | MI-4 | MT7621 | NAND, 128 MiB | 0 | 20,971,520 | 4.4.302 |
| `rt-ac1200gu` | RT-AC1200GU | MT7621 | SPI NOR, 16 MiB | 1 | 16,187,392 | 4.4.302 |
| `snr-me1` | SNR-ME1 | MT7621 | SPI NOR, 16 MiB | 1 | 16,187,392 | 4.4.302 |
| `mi-r3gv2` | MI-R3Gv2 | MT7621 | SPI NOR, 16 MiB | 0 | 15,204,352 | 4.4.302 |
| `mi-r3g` | MI-R3G | MT7621 | nand, 128 MiB | 1 | 20,971,520 | 4.4.302 |
| `newifi` | NEWIFI | MT7621 | SPI NOR, 32 MiB | 2 | 32,702,464 | 4.4.302 |
| `newifi3` | NEWIFI3 | MT7621 | SPI NOR, 32 MiB | 1 | 24,838,144 | 4.4.302 |
| `a3004ns` | A3004NS | MT7621 | SPI NOR, 16 MiB | 1 | 16,187,392 | 4.4.302 |
| `newifi-mini` | NEWIFI-MINI | MT7620 | SPI NOR, 16 MiB | 1 | 16,187,392 | 4.4.302 |
| `mi-3-spi` | MI3-SPI | MT7620 | SPI NOR, 16 MiB | 1 | 16,187,392 | 4.4.302 |
| `mi-3` | MI-3 | MT7620 | nand, 128 MiB | 1 | 16,777,216 | 4.4.302 |
| `rt-n56u` | RT-N56U | RT3883 | parallel NOR, 8 MiB | 2 | 7,929,856 | 4.4.302 |
| `rt-n56ub1` | RT-N56UB1 | MT7621 | SPI NOR, 16 MiB | 2 | 16,187,392 | 4.4.302 |
| `mi-4c` | MI-4C | MT7628 | SPI NOR, 16 MiB | 0 | 15,007,744 | 4.4.302 |
| `archer-c20-v4` | TL_C20-V4 | MT7628 | SPI NOR, 8 MiB | 0 | 7,733,248 | 4.4.302 |
| `k2p` | K2P | MT7621 | SPI NOR, 16 MiB | 0 | 15,532,032 | 4.4.302 |
| `rt-n14u` | RT-N14U | MT7620 | SPI NOR, 16 MiB | 1 | 16,187,392 | 4.4.302 |

Check the DTB model, active storage controller and partition layout.
Compare the effective kernel configuration and module vermagic, and
verify USB host and power configuration where the board has USB.
For NAND, also check image alignment and the board-specific NAND driver.
For SNR-ME1, retain the MT7610E WNM image check in every profile.
Record the delivered image size and SHA-256 for each profile before promotion. TP-Link v3 boards deliver an update `.bin` and a separately checksummed `tp_recovery.bin`.

The original staged rollout sequence is historical. The current Builder
registry has 19 enabled board IDs and selects Linux 4.4.302 for all of them.
The table above records recipe inputs, not hardware acceptance. Check each
board's [port notes](../../../../../../docs/BOARD-PROFILE-ARCHITECTURE.md) and
[project status](../../../../../../docs/PROJECT-STATUS.md) for image and device
evidence; do not infer loader compatibility from a successful build.

### ASUS RT-AC1200GU image evidence

[Run 52003419550](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/52003419550)
built revision `a9076fb80d0c3a10a7846a9fa158290e5301174c`.
All three module reports identify Linux 4.4.302. The downloaded TRX files
and configurations passed their checksum manifests.

| Profile | TRX bytes | SHA-256 |
|---|---:|---|
| Standard | 13,607,152 | `1c64de2e3905c3c12034515e1bcda19b1506811ce361a88c37743b14cfcd22c7` |
| SQM | 13,639,266 | `9a1636de82a0787c4cab553a413405124754be00f1a9cbaad2ab3323c689c654` |
| IoT | 13,963,146 | `a419e54d7d1e20d4da3cb6cf117a35617919bd0fed255ca1bf4e076b958736c5` |

The TRX ceiling is 16,187,392 bytes. This run skipped ZIP packaging.
Physical validation remains pending.

### Xiaomi Mi Router 3G NAND image evidence

[Run 52009142184](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/52009142184)
built revision `52758d6a70f882cc458e4ad1b86a0ac3cb656e64`.
All three module reports identify Linux 4.4.302. The downloaded TRX files
matched their checksum manifests.

| Profile | TRX bytes | SHA-256 |
|---|---:|---|
| Standard | 13,933,602 | `57442b29c7394012b262f1a71afed0793aedbe92356b217d0663f068cc833903` |
| SQM | 13,968,624 | `4780cc4b839dd8c13dd901ad5a18db6e40ae1e8bdfacb5da60c68b29e0add317` |
| IoT | 14,288,492 | `92f9b4e30261bde2016ad20c4d687f8abb2e155e1be283028f02427f627c9acd` |

The TRX ceiling is 20,971,520 bytes. Physical validation remains pending.

### Xiaomi Mi Router 3G v2 SPI image evidence

[Run 52013135380](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/52013135380)
built candidate revision `f51967917682d84f3a4c39b028df5d3eb99582e5`.
All three module reports identify Linux 4.4.302. The downloaded TRX files
matched their checksum manifests.

| Profile | TRX bytes | SHA-256 |
|---|---:|---|
| Standard | 12,022,969 | `c2ff04e2809c359b621045c463a183fab75cb78333b14e2d931425781caeee3a` |
| SQM | 12,062,707 | `e9b1e0187bc1671420f607897eeb38d91d4054d8db8fe319f068d96fca45c7b3` |
| IoT | 12,406,875 | `84c9b40a1bf85293c4da145039e62f75655cb12ec13291007392d4cfbddafaf7` |

The TRX ceiling is 15,204,352 bytes. Physical validation remains pending.

### SNR-CPE-ME1 MT7610E image evidence

[Run 52015673959](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/52015673959)
built revision `21b09f966403d787e1965907f483d63c82fd4469`.
All three profiles passed the 5 GHz WNM image check and reported kernel
module release 4.4.302. The TRX files matched their checksum manifests.

| Profile | TRX bytes | SHA-256 |
|---|---:|---|
| Standard | 13,415,524 | `135493fe9b4d5a700f1dfe182c52cb6943258345fff041c10c58a7d387f660d9` |
| SQM | 13,460,794 | `e263e4699c167c3794c473677fa03f0dc64e93e8f15208ff42e8c22913464450` |
| IoT | 13,742,418 | `6bd570d9d3a634b918d28766c852363d49939e612b08fc050a41c8bf30bd0d0f` |

The TRX ceiling is 16,187,392 bytes. The local ZIP passed inner checksum
validation and has SHA-256
`8bc479a4aab91976c6030f5706335e0ceefe791d5dc543cdb8eac8f2d525a694`.
Physical BTM validation remains pending.

## Conflicts

Git merged all other files without conflicts. That does not prove that the merged
code behaves correctly.

One clean merge needed a fix: `arch/mips/ralink/of.c` exported `rt_sysc_membase`
twice, because the SDK already had that change on another line. The other 340
files changed on both sides were searched for symbols and lines added twice.

| File | Resolution |
|---|---|
| `arch/mips/kernel/setup.c` | The SDK calls `device_tree_init()` later; that stays. Added the 4.4.302 top-down allocation for `sparse_init()`. |
| `arch/mips/math-emu/cp1emu.c` | Same fix on both sides; the SDK version also counts the instructions. |
| `net/ipv6/route.c` | Kept the SDK per-interface route tables; added the 4.4.302 VRF table lookup. |
| `net/core/netpoll.c` | 4.4.302 code; the SDK check for an empty device name stays. |
| `mm/memblock.c`, `fs/fs-writeback.c` | 4.4.302 code. |
| `kernel/exit.c` | 4.4.302 futex exit handling; the SDK `schedtune` call stays. |
| `include/linux/thread_info.h` | SDK version, which already contains the change. |
| `drivers/mtd/mtdpart.c` | 4.4.302 error handling; the SDK firmware split runs after a partition is added. |
| `drivers/mtd/nand/nand_base.c` | 4.4.302 `nand_cleanup()`. |
| `fs/ext4/ioctl.c`, `fs/ext4/xattr.c` | 4.4.302 fixes on the SDK trim flags and extended attribute cache. |
| `fs/f2fs/dir.c`, `fs/f2fs/namei.c` | SDK version (newer than 4.4). |
| `drivers/usb/gadget/configfs.c` | 4.4.302 locking; the SDK Android branch stays. |
| `drivers/tty/serial/8250/8250_mtk.c` | 4.4.302 baud rate fix and the SDK DMA setup. |
| `drivers/mmc/host/mtk-sd.c` | 4.4.302 code. |
| `scripts/dtc/dtc-lexer.lex.c_shipped` | SDK version; both fix the build with GCC 10. |

## Our patches on the new kernel

| Patch | Result |
|---|---|
| Routing table header (`net/core/fib_rules.c`) | 4.4.302 contains it. The update leaves that line out because the shared recipe step adds it. |
| `linux-4.4-imq.diff` with `apply-imq-vendor.py` | Same four rejected hunks as on 4.4.198, adapted by the same script. |
| `wan-port-runtime.diff` | Applies unchanged. |
| `ipv4-raw-bind-lock.patch` | 4.4.302 contains it. Only the optional candidate job uses this patch. |
