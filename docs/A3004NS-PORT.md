# TOTOLINK A3004NS — source audit and port status

**Status** — Donor source audit recorded. The independent Linux 4.4.198 recipe and image have not been built. **NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**.

## Pinned Padavan source profile

The saved Nilabsent board snapshot is pinned by [`SOURCE.json`](../reference/boards/nilabsent-padavan-ng/SOURCE.json) to revision `14e4fac1ca24ab15278378d3e994db82fc9bcdda`. Its `TOTOLINK/A3004NS` directory includes `board.h`, `board.mk`, a Linux 3.4 kernel configuration and a partition pointer. Their SHA-256 values are recorded in the source manifest.

- `board.mk` selects MT7621, product `A3004NS`, one USB port, MT76x2 and MT76x3 AP drivers.
- The saved kernel profile selects 256 MiB RAM, a 16 MiB SPI flash, MT7603E for 2.4 GHz, and MT7612E for 5 GHz. Its radio EEPROM offsets are `0x40000` and `0x48000` in the donor configuration.
- `board.h` assigns Reset GPIO 18, WPS GPIO 15 and the USB LED to GPIO 7. It describes both radios as 2x2.
- `partitions.config` points to [`pt_ralink_16m.config`](../reference/boards/nilabsent-padavan-ng/trunk/configs/boards/pt_ralink_16m.config), with Factory at `0x40000`, firmware starting at `0x50000` with a `0xf70000` byte limit, and Storage at `0xfc0000` with `0x40000` bytes.

These values define the starting Padavan profile for the software port. They do not prove which hardware revision is in hand or which layout its current bootloader accepts.

## Independent hardware evidence

The [A3004NS product sheet](https://www.simet.com.tr/documents/product/D2D0A0A4-EFCD-99C4-6FFFB2AFFCD6A5CD.pdf) lists four gigabit LAN ports, one gigabit WAN port, one USB 3.0 port and five antennas. It advertises 300 Mbps on 2.4 GHz and 1.3 Gbps on 5 GHz. It does not identify the SoC, flash chip, RAM size or exact radio chips. Its antenna and data-rate description differs from the donor's 2x2 radio profile.

The [Breed model list](https://github.com/xiv3r/Breed/blob/main/README.md#L299-L301) names a dedicated TOTOLINK A3004NS bootloader build with 256 MiB DDR and reports Reset GPIO 4 and WPS GPIO 3. Those button values differ from the saved Padavan `board.h`. The [2019 Padavan/Breed report for an A3004NS unit](https://woodenrobot.me/2019/09/17/A3004NS/) records a partition table with a `0x20000` bootloader, `0x10000` Config and Factory regions, and 1 MiB Storage. The same report uses Breed's `0x50000` public flash layout when loading Padavan. It does not identify the unit's exact hardware revision or establish the stock loader's accepted image map.

OpenWrt has a profile for the separate [ipTIME A3004NS-dual](https://git.openwrt.org/openwrt/staging/hauke/tree/target/linux/ramips/dts/mt7621_iptime_a3004ns-dual.dts?h=288738c59de0eeca1a0d2042882445ad54d95fe7). That product's GPIO and flash details are not used as direct TOTOLINK A3004NS values. TOTOLINK also states that product hardware versions may require matching firmware in its [hardware-version guidance](https://m.totolink.net/portal/article/index/id/214/cid/6.html).

## Port decision

Build the software candidate from the pinned Padavan A3004NS profile and its 16 MiB template. Give the candidate its own Linux 4.4.198 board configuration, DTS, kernel profile, recipe, packager and final image gates. Preserve the donor's USB capability so USB/IP and USB printing remain in the parity audit with WR1200JS. Integrate Band Steering for both donor radios and verify each module, ABI, service, Classic control and final TRX.

Keep the button GPIO, antenna/radio description, exact revision and bootloader flash map marked unverified. Image checks can prove the selected model ID, build format, CRC, contents, size limit and SHA-256. They cannot resolve these hardware differences or confirm booting. The resulting ZIP must carry **NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**.
