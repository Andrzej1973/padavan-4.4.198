# Linux 4.4.302 for WR1200JS and Xiaomi Mi Mini

NOT TESTED ON HARDWARE. The release images of WR1200JS and Xiaomi Mi Mini use
this kernel; the other boards stay on 4.4.198. WR1200JS turns it on with
`linux_update: true` in the three-image workflow. A recipient board turns it on
with `"linux": "4.4.302"` in `tools/recipient/boards.json`.

The image header stores each version number in one byte, so 302 appears there as
46. The upgrade page compares the model, size and checksums, not this number.
The file name and the firmware version page show 4.4.302.

Linux 4.4.302 is the last 4.4 release of kernel.org (3 February 2022).
`update.patch.xz` is the difference between the pinned SDK kernel (4.4.198 with
vendor and Android changes) and its three-way merge with 4.4.302. The merge base
is the unmodified 4.4.198. [The preparation script](../../../../tools/prepare-linux-4.4.302.py)
checks the SHA-256 and applies the patch to the untouched SDK checkout.

Left as in the SDK: `Documentation/` and `arch/` other than MIPS, `drivers/android`,
`drivers/rtc/rtc-mt6397.c` and `include/linux/arm-smccc.h`. These routers do not
build them. The MediaTek MT7603E and MT7612E drivers and the `raeth` Ethernet
driver are unchanged by the merge.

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
