# Phicomm K2P A1/A2 port

Target Linux 4.4.302 on the unmodified MediaTek K2P A1/A2. This
candidate is at hardware-contract review. B-series and USB variants
require their own hardware contracts.

| Item | Evidence and integration checkpoint |
| --- | --- |
| SoC and RAM | The preserved K2P profile selects MT7621 and 128 MiB. Compare the MT7621 recipient recipe before adding board-specific preparation. |
| Radio | The donor selects MT7615 DBDC with 2x2 antennas in each band and preserves its board-specific L1 profile and SKU data. Locate and verify the corresponding OEM driver, firmware and license at the pinned SDK revision. Check the two AP interfaces and the steering ABI independently before enabling steering. |
| Ethernet | Verify the physical LAN/WAN order against the board reference and adapt it to the Linux 4.4 switch backend. |
| Flash | The hardware reference shows SPI NOR, protected boot/environment and Factory partitions, and a firmware region starting at 0xA0000. Establish the Padavan writable boundaries, storage needs and OEM image header separately before setting a package size limit. |
| Calibration and MAC | The hardware reference uses Factory data and documents separate MAC handling for 5 GHz. Verify OEM offsets and address derivation for both APs and Ethernet. Preserve Factory as read-only. |
| USB | The stock donor identifies zero USB ports. Use the existing no-USB image checks. |

The primary Padavan reference is the preserved K2P board directory
from vipshmily/padavan-4.4 revision
c25283e915a2a00a763774dd255b14aff997285e. The [pinned OpenWrt
DTS](https://github.com/openwrt/openwrt/blob/3ea6125c501e3adc81227cc69fb9e28eec69f2b8/target/linux/ramips/dts/mt7621_phicomm_k2p.dts)
is hardware cross-check evidence. Its driver and image format are
outside this recipe.

The next gate is a K2P-specific kernel/radio probe. After the probe,
verify Classic AP control, ROMFS, image header and size, then use
the existing packager and artifact checks for the supported profiles.
No image or physical test evidence exists for this Builder port yet.
