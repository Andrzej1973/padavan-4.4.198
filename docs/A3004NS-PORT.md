# TOTOLINK A3004NS port audit

**Current software-build evidence (2026-12-24):** [CI build #66](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52184496655) built Standard, SQM and IoT on Linux 4.4.302 at `7dcda92f6384b2676b00f50440d566f46d020e42`. The downloaded board ZIP passed SHA256SUMS verification; TRX sizes and ZIP SHA-256 are recorded in [image evidence below](#linux-44302-image-evidence). **Not tested on hardware.** The older [run #51631716220](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51631716220) is preserved as an earlier-build record.

The pinned [Padavan 3.4 donor](../.internal/firmware/reference/boards/nilabsent-padavan-ng/SOURCE.json)
selects MT7621, MT7603E for 2.4 GHz, MT7612E for 5 GHz, one USB port,
GMAC2 on internal switch port P5, WAN PHY 0 and LAN PHYs 1 through 4.
The donor points to the 16 MiB Ralink partition template. Its radio offsets
are absolute flash addresses and must be reconciled with the Factory-relative
offsets expected by the pinned Linux 4.4 SDK.

The [product datasheet](https://www.simet.com.tr/documents/product/D2D0A0A4-EFCD-99C4-6FFFB2AFFCD6A5CD.pdf)
describes the external ports. A [published device report](https://woodenrobot.me/2019/09/17/A3004NS/)
records a different bootloader partition size from the donor assumptions.
Resolve that discrepancy for the intended hardware and loader before assigning
partition offsets or generating a release TRX. The similarly named ipTIME
A3004NS-dual has its own board definition and is not the selected donor.

The port now uses the WR1200JS Classic service recipe with the board-specific
MT7621 hardware profile. Standard, SQM and isolated IoT images passed the
Linux 4.4.302 CI and package checks linked above. This is image-build evidence;
stock-loader compatibility, the actual flash layout on the target revision and
physical WAN/LAN, radio, USB and LED behavior remain unverified. Do not treat
 the donor flash table below as permission to install an image.


## Flash layouts observed in the sources

- The [donor template](../.internal/firmware/reference/boards/nilabsent-padavan-ng/trunk/configs/boards/pt_ralink_16m.config)
  assigns Bootloader `0x30000` bytes, Config at `0x30000`, Factory at
  `0x40000`, Firmware at `0x50000` with a `0xf70000`-byte limit,
  and Storage at `0xfc0000`.
- The [device report](https://woodenrobot.me/2019/09/17/A3004NS/) describes
  two stages on the same device. The initial Padavan build lists a
  `0x20000`-byte Bootloader and a `0xec0000`-byte Firmware_Stub.
  Later, the author selects the Breed layout with firmware at `0x50000`.
  The report therefore provides evidence for the selected Breed firmware
  offset; it does not independently establish the full donor partition table.

Use the 16 MiB Breed layout as the candidate for the first software build.
Verify the exact loader variant and Factory placement before treating it as
installable. Keep the earlier partition scheme outside this candidate.


## Linux 4.4 candidate device tree

The candidate DTS uses the Padavan MT7621 GMAC2 topology and the selected Breed
partition map. The donor identifies Reset as GPIO 18 and WPS as GPIO 15.
Both inputs use the active-low convention in this candidate. Confirm their
polarity and USB LED behavior before claiming hardware validation. No LED
polarity is assumed in the DTS.

## Using the Classic profiles

**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

These images target the TOTOLINK A3004NS with the 16 MiB Breed flash layout and
firmware at `0x50000`. They do not fit the ipTIME A3004NS-dual.
Confirm the loader layout and ensure you have a working recovery path before
installing any image.

- Standard provides the main and guest Wi-Fi networks.
- SQM adds CAKE, which starts disabled by default.
- IoT adds the isolated 2.4 GHz network. Apply changes and save the profile to
  storage. Reboot after IoT profile changes before changing the main or guest
  settings on the same radio.

[IoT instructions in English](WR1200JS-RA2-USER-GUIDE-EN.md) ·
[IoT instructions in Ukrainian](WR1200JS-RA2-USER-GUIDE-UK.md).

## Linux 4.4.302 image evidence

[CI build 66](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52184496655)
verified Standard, SQM and IoT from revision `7dcda92f6384b2676b00f50440d566f46d020e42`.
The TRX sizes were 13,601,271, 13,631,857 and 13,958,297 bytes, respectively.
The local board ZIP passed SHA256SUMS verification. Its SHA-256 is
`06f569484d13f5938c47aaabace7086d81222a312a453ad59544af0780905d1d`.
