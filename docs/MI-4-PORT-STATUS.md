# Xiaomi Mi 4 (MI-4) profile

The central profile is `.internal/firmware/boards/profiles/mi-4.config`, alongside WR1200JS and Mi Mini. It holds the Standard selectors used by the port, with MI-4 identity and USB hardware services disabled. No existing WR1200JS or Mi Mini selector was changed.

## Board evidence

The preserved source is `.internal/firmware/reference/boards/plumbum-13-padavan-4.4-tplink/trunk/configs/boards/MI-4`: board.h, board.mk, kernel-4.4.x.config and l1profile.dat. Its board.mk declares MT7621, 128 MiB RAM and zero USB ports. The kernel selects MT7603E/mt76x3 and MT7612E/mt76x2, device tree `mi-4`, NAND and UBI, with calibration offsets 0 and 0x8000. GPIOs and Ethernet port count differ from WR1200JS.

The pinned firmware base already supplies `arch/mips/boot/dts/ralink/mi-4.dts`: NAND firmware partition at 0x600000, length 0x1400000. These are source defaults, not confirmation of the user's bootloader or actual installed partition layout. WR1200JS SPI layout and image must never be substituted.

## Current port

The R4 port uses WR1200JS Classic release #39 (`1dad304e7511953940d905499c555c296843368b`) as the shared software baseline and the pinned SDK MI-4 files for hardware configuration. The current profile and Band Steering repairs are in `main`. See the [port plan](MI-4-PORT-PLAN.md).

## Current status — 2026-12-24

[Run #51631716220](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51631716220) built Standard, SQM and IoT with the WR1200JS recipe at `75f7797bdd5788fdb9ebd6462bd744e554b1233c`. [Sizes, SHA-256 and limits of the checks](evidence/MT7621-RECIPIENTS-2026-12-24.md). The entries below are earlier history.

## Shared-update status — 2026-12-23

In main bundle run [#51329192536](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51329192536), Standard and SQM completed, while IoT stopped on repeated driver preparation. The local probe now checks the prepared driver receipt. The current branch also adds final-ROMFS service-version and MT7612E WNM image gates to each R4 profile and includes the required reports in the packager. These latest changes have no fresh full image run. MI-4 has no USB port, so USB/IP and USB-dependent services remain excluded.

- **Kernel:** [CI](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50526730360) confirmed the MI-4 DTB, both radio modules and linked MT7612E WNM handlers. The reported cache counts were 123 direct hits and 968 preprocessed hits.
- **Standard:** [CI image](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50535463778) at `77eae619220839b127bc7149d857720a283476ae` passed the MI-4 NAND envelope, CRC, 903 ROMFS entries and the packaged 5 GHz WNM checks. The downloaded TRX is 11,117,052 bytes with SHA-256 `b5fe89ffef5f0fa2a9ff71067e618c71f57720b5c67f7f7f069bbcf54765137d`. Not tested on hardware.
- **SQM:** [CI image](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50539439017) at `77eae619220839b127bc7149d857720a283476ae` passed the image audit with CAKE factory OFF. The release packager independently accepted the downloaded artifact and verified SHA-256 `549ebae1a85134e6fc407ab867a2f419b7cf09733964a59f41e68935b0ec764b`. Not tested on hardware.
- **IoT:** The RC/HTTPD and native NVRAM source preparation passed locally. In [the first three-profile run](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50606579653), Standard and SQM passed and IoT hit an MT7603E build error. The R4 IoT build now applies the release SDK feature guards before compiling the kernel, with FT enabled and the IGTK helper gated by PMF. [Validation of all three profiles at the corrected revision](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50608092511) covers the target module and final image.
- **Release:** The historical [three-profile CI run #3](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50610327770) passed target, image and packaging audits for revision `82a0455b2ae336e351f2c838f5f439ce2a95d9bc`. Its pre-release page has been removed. No current R4 GitHub Release exists. A fresh main bundle run must confirm Band Steering executables in every TRX with the pinned SSP toolchain before publication.

The board catalog routes MI-4 through the [shared recipient workflow](../.github/workflows/mt7621-recipient-firmware.yml). The WR1200JS single-image workflow retains its own recipe filter.

## Using the Classic profiles

**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

These images target the Xiaomi Mi Router 4 with 128 MiB NAND flash. Confirm the
board and ensure you have a working recovery path before installing any image.

- Standard provides the main and guest Wi-Fi networks.
- SQM adds CAKE, which starts disabled by default.
- IoT adds the isolated 2.4 GHz network. Apply changes and save the profile to
  storage. Reboot after IoT profile changes before changing the main or guest
  settings on the same radio.

[IoT instructions in English](WR1200JS-RA2-USER-GUIDE-EN.md) ·
[IoT instructions in Ukrainian](WR1200JS-RA2-USER-GUIDE-UK.md).

## Linux 4.4.302 image evidence

[CI build 72](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52184974596)
verified Standard, SQM and IoT from revision `fffe654675ba77f4293bf2733d4bd0a3f4a1f88e`.
The TRX sizes were 12,674,623, 12,709,981 and 13,090,685 bytes, respectively.
The board ZIP and its internal checksums were verified locally. ZIP SHA-256:
`b0a075dea0f2529351b2479a9ef9b6675deb2cea8441803bf3cfd5bc2a49b401`.
