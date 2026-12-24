# TOTOLINK A3004NS — source audit and port status

**Status (2026-12-24)** — The pinned donor profile and current source differences are documented below. A prior CI run built the independent kernel, DTB and radio modules. The current candidate DTB check failed in run #51285798637, before firmware image validation. The independent firmware configuration, three image profiles and packager are not complete. **NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**.

## Pinned Padavan source profile

The saved Nilabsent board snapshot is pinned by [SOURCE.json](../reference/boards/nilabsent-padavan-ng/SOURCE.json) to revision `14e4fac1ca24ab15278378d3e994db82fc9bcdda`. The A3004NS `board.h`, `board.mk`, Linux 3.4 kernel configuration and partition pointer match the SHA-256 values recorded in that manifest.

- `board.mk` selects MT7621, product `A3004NS`, one USB port, MT76x2 and MT76x3 AP drivers.
- The saved kernel profile selects 256 MiB RAM, 16 MiB SPI flash, MT7603E for 2.4 GHz and MT7612E for 5 GHz. Radio EEPROM offsets are `0x40000` and `0x48000` in the donor configuration.
- `board.h` assigns Reset GPIO 18, WPS GPIO 15 and the USB LED to GPIO 7. It describes both radios as 2x2.
- `partitions.config` points to [pt_ralink_16m.config](../reference/boards/nilabsent-padavan-ng/trunk/configs/boards/pt_ralink_16m.config). The template places Factory at `0x40000`, firmware at `0x50000` with a `0xf70000` byte limit, and Storage at `0xfc0000` with `0x40000` bytes.

## Independent hardware evidence

The [A3004NS product sheet distributed by SIMET](https://www.simet.com.tr/documents/product/D2D0A0A4-EFCD-99C4-6FFFB2AFFCD6A5CD.pdf) lists four gigabit LAN ports, one gigabit WAN port, one USB 3.0 port and five antennas. It advertises 300 Mbps on 2.4 GHz and 1.3 Gbps on 5 GHz. It does not identify the SoC, flash chip, RAM size or radio chipsets. Its antenna and rate description differs from the donor's 2x2 radio profile.

The [Breed model list](https://github.com/xiv3r/Breed/blob/main/README.md#L299-L301) names a dedicated A3004NS bootloader build with 256 MiB DDR and reports Reset GPIO 4 and WPS GPIO 3. Those button values differ from the saved Padavan `board.h`. A [2019 Padavan/Breed report for an A3004NS unit](https://woodenrobot.me/2019/09/17/A3004NS/) records an MTD table with a `0x20000` byte bootloader, `0x10000` Config and Factory regions, and 1 MiB Storage. The same report uses Breed's `0x50000` public flash layout when loading Padavan. It does not identify the unit's exact hardware revision or establish the stock loader's accepted image map.

OpenWrt has a profile for the separate [ipTIME A3004NS-dual](https://git.openwrt.org/openwrt/staging/hauke/tree/target/linux/ramips/dts/mt7621_iptime_a3004ns-dual.dts?h=288738c59de0eeca1a0d2042882445ad54d95fe7). That product's GPIO and flash details are not direct evidence for TOTOLINK A3004NS.

## Existing Linux 4.4 candidate

The existing branch `codex/a3004ns-port` contains an A3004NS board profile, kernel configuration, DTS and kernel-only workflow. The DTS uses the Padavan Ralink 16 MiB partition template and includes the GMAC2 switch description. It sets Reset and WPS to the donor GPIO values and marks both active-low. The public Breed model list reports different reset and WPS GPIOs. The available sources do not settle that difference or prove the candidate's Ethernet and switch mapping for the exact hardware revision.

Kernel validation run [#51284819680](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51284819680) completed successfully for the candidate kernel, DTB and two radio modules at commit `3f8c35ee8eb9e97cbe59e465815ec4b2c13c67c3`. A later run [#51285798637](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51285798637) failed in the inline DTB partition-layout parser. No full ROMFS or TRX was built, and these kernel runs do not establish firmware-image or runtime acceptance.

## Port work still required

Keep the donor's USB capability so USB/IP and USB printing remain in the parity audit with WR1200JS. Complete a separate Linux 4.4 firmware configuration, Band Steering integration for both radios, the callable three-profile build recipe, final ROMFS and TRX gates, and a board packager connected to the main bundle.

Record the current donor partition map as the software candidate. Keep the hardware revision, GPIO conflict, Ethernet mapping and stock-loader flash map unresolved until stronger model-specific evidence is available. The final image verifier can prove product identity, selected layout, CRC, contents, size limit and SHA-256. Those checks cannot establish booting on hardware. The resulting ZIP must carry **NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**.
