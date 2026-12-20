# Xiaomi Mi 4 (MI-4) profile

The central profile is `configs.build/mi-4.config`, alongside WR1200JS and Mi Mini. It copies the current WR1200JS package selectors, including disabled optional packages, and changes the product identity to MI-4. No existing WR1200JS or Mi Mini selector was changed.

## Board evidence

The preserved source is `reference/boards/plumbum-13-padavan-4.4-tplink/trunk/configs/boards/MI-4`: board.h, board.mk, kernel-4.4.x.config and l1profile.dat. Its board.mk declares MT7621, 128 MiB RAM and zero USB ports. The kernel selects MT7603E/mt76x3 and MT7612E/mt76x2, device tree `mi-4`, NAND and UBI, with calibration offsets 0 and 0x8000. GPIOs and Ethernet port count differ from WR1200JS.

The pinned firmware base already supplies `arch/mips/boot/dts/ralink/mi-4.dts`: NAND firmware partition at 0x600000, length 0x1400000. These are source defaults, not confirmation of the user's bootloader or actual installed partition layout. WR1200JS SPI layout and image must never be substituted.

## Current port

The R4 port uses WR1200JS Classic release #39 (`1dad304e7511953940d905499c555c296843368b`) as the shared software baseline and the pinned SDK MI-4 files for hardware configuration. The active branch is `codex/mi-4-port`. See the [port plan](MI-4-PORT-PLAN.md).

- **Kernel:** [CI](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50526730360) confirmed the MI-4 DTB, both radio modules and linked MT7612E WNM handlers. The reported cache counts were 123 direct hits and 968 preprocessed hits.
- **Standard:** [CI image](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50535463778) at `77eae619220839b127bc7149d857720a283476ae` passed the MI-4 NAND envelope, CRC, 903 ROMFS entries and the packaged 5 GHz WNM checks. The downloaded TRX is 11,117,052 bytes with SHA-256 `b5fe89ffef5f0fa2a9ff71067e618c71f57720b5c67f7f7f069bbcf54765137d`. Not tested on hardware.
- **SQM:** [CI image](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50539439017) at `77eae619220839b127bc7149d857720a283476ae` passed the image audit with CAKE factory OFF. The release packager independently accepted the downloaded artifact and verified SHA-256 `549ebae1a85134e6fc407ab867a2f419b7cf09733964a59f41e68935b0ec764b`. Not tested on hardware.
- **IoT:** The RC/HTTPD and native NVRAM source preparation passed locally. In [the first three-profile run](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50606579653), Standard and SQM passed and IoT hit an MT7603E build error. The R4 IoT build now applies the release SDK feature guards before compiling the kernel, with FT enabled and the IGTK helper gated by PMF. [Validation of all three profiles at the corrected revision](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50608092511) covers the target module and final image.
- **Release:** [Three-profile CI run #3](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50610327770) passed the target module, image and packaging audits for revision `82a0455b2ae336e351f2c838f5f439ce2a95d9bc`. The [published pre-release](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/xiaomi-r4-classic-82a0455b) is labeled **Not tested on hardware** and includes one ZIP with SHA-256 `f97c50c47fc6b523bcd1427223eb9aff025143b6f56866eca21f018c18406efd`.

The dedicated R4 workflow produces independently audited artifacts. The shared board catalog still needs an MI-4 recipe before it can dispatch this workflow.
