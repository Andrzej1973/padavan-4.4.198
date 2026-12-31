# ASUS RT-N14U — preparation for Linux 4.4.302

**Development status:** research candidate only. Not build-enabled, no firmware recipe, no image and no physical-device acceptance.

**Target:** ASUS RT-N14U, upstream hardware reference C1, MediaTek MT7620N, 64 MiB RAM, 16 MiB SPI NOR, one 2.4 GHz radio and one USB 2.0 host port.

> **Do not flash an image for this candidate.** The flash map, GPIO wiring, factory-data handling, radio integration and stock-loader contract have not been reconciled for the exact retail hardware revision.

## 1. Source provenance already present in this repository

The Nilabsent Padavan-NG donor snapshot is already vendored under
`.internal/firmware/reference/boards/nilabsent-padavan-ng/`. Its
`SOURCE.json` pins repository
[`nilabsent/padavan-ng`](https://github.com/nilabsent/padavan-ng) at commit
[`14e4fac1ca24ab15278378d3e994db82fc9bcdda`](https://github.com/nilabsent/padavan-ng/commit/14e4fac1ca24ab15278378d3e994db82fc9bcdda).
The RT-N14U donor files are already included; do not copy them a second time.

| Donor file | SHA-256 | Bytes |
| --- | --- | ---: |
| `board.h` | `0b35ca3683af3359928feb42ea32345122a8639a4dda8b25d0d96b53ac31e096` | 887 |
| `board.mk` | `f6eedb82381bfa7b791b301d7125e8c3dd8525f0dd11da2876852ee4af328b9c` | 352 |
| `kernel-3.4.x.config` | `b237e52f59263aea3cc39e95be5bec7bdd6e42072a3a4972ad1603328e3ce068` | 52,634 |
| `partitions.config` | `145b8fd070fd01547e8e21fc1cce79db707825a5ac2b270cea16b1f9337e29f5` | 26 |

The donor `partitions.config` points to `trunk/configs/boards/pt_ralink_16m.config`.
The original template is also present in the pinned snapshot.

## 2. Hardware facts and confidence

| Item | Current finding | Evidence / confidence |
| --- | --- | --- |
| SoC | MediaTek MT7620N, single 600 MHz MIPS core | OpenWrt C1 device data and Padavan board profile |
| RAM | 64 MiB | Padavan kernel config selects `RT2880_DRAM_64M` and `RALINK_RAM_SIZE=64`; OpenWrt device data agrees |
| Flash | 16 MiB SPI NOR | OpenWrt C1 DTS and device data |
| Wi-Fi | 2.4 GHz 802.11b/g/n, 2×2; no 5 GHz radio | Padavan `BOARD_HAS_5G_11AC 0`, two 2.4 GHz antennas; OpenWrt C1 profile |
| Ethernet | Five 10/100 ports: one WAN and four LAN | OpenWrt C1 device data and DTS port map `wllll` |
| USB | One USB 2.0 host port | Padavan `BOARD_NUM_USB_PORTS=1`; ASUS manual |
| Bootloader | U-Boot | OpenWrt C1 device data |
| Serial | Internal 3.3 V TTL header reported, 57600 8N1 | OpenWrt hardware reference; physical header not inspected |

The C1 hardware description is an upstream reference, not confirmation of the
revision of a physical unit. RT-N14U revision identity must be confirmed before
any image is treated as a device target.

## 3. Critical blockers

### 3.1 Flash-map disagreement — blocking

The Padavan-NG donor uses this 16 MiB layout:

| Partition | Offset | Size |
| --- | ---: | ---: |
| Bootloader | `0x000000` | `0x030000` |
| Config | `0x030000` | `0x010000` |
| Factory | `0x040000` | `0x010000` |
| Firmware | `0x050000` | `0xF70000` |
| Storage | `0xFC0000` | `0x040000` |

The OpenWrt C1 DTS instead describes Firmware at `0x50000` with size
`0xFB0000`, ending at the end of the 16 MiB flash, and does not declare the
separate 256 KiB Storage partition.

These maps cannot both describe the same firmware/storage boundary. Do not
silently choose the larger OpenWrt range or assume the Padavan template matches
the stock U-Boot contract. Before selecting an image limit, inspect the exact
stock firmware layout and bootloader expectations for the target revision.
Until then, `firmware_limit` is intentionally omitted from the development
registry entry.

### 3.2 Factory data and MAC addresses — blocking

The OpenWrt C1 DTS identifies Factory at `0x40000`, reads the Wi-Fi EEPROM
from Factory offset `0x0`, and reads a MAC address at Factory offset
`0x4`. Factory occupies `0x10000` bytes in both descriptions.

The image must never erase or overwrite Bootloader, Config or Factory. The
eventual port must document exactly how the Padavan 4.4 startup path obtains
the radio calibration and LAN/WAN MAC addresses, and must validate the
offsets against the exact board. Do not invent a second MAC offset from the
single OpenWrt DTS cell.

### 3.3 GPIO and LED mapping — blocking

The donor `board.h` defines Reset GPIO 1, WPS GPIO 2 and LED values
72/43/41/40/42. The OpenWrt C1 DTS expresses LEDs through GPIO banks
(`gpio2` and `gpio3`) and also uses GPIO 1/2 for Reset/WPS.

The button identities are consistent at the source level, but LED numbering,
bank offsets, polarity and the apparent difference between the two descriptions
must be reconciled before preparing a Padavan DTS or enabling LED controls.
Do not copy the LED numbers into a new DTS without translating the GPIO
numbering convention.

### 3.4 MT7620 radio adapter — blocking

The current `tools/mt7620/kernel.py` adapter is tailored to the Mi Mini
hardware path. Its radio options explicitly enable the MT7612E 5 GHz path and
Mi Mini-specific radio flags. RT-N14U is a single-radio, 2.4 GHz MT7620N
device; its donor `board.h` explicitly sets `BOARD_HAS_5G_11AC 0`.

Create a board-specific radio description or extend the adapter with an
explicit single-band MT7620N mode. Do not inherit Mi Mini's MT7612E, 5 GHz,
128 MiB RAM assumptions or 5 GHz WNM/Band Steering checks. The old donor
kernel config contains generic MT76X2 selectors, but that is not evidence that
this board has a 5 GHz radio.

The Padavan donor selects `RT2860V2_AP` for the 2.4 GHz radio and enables
MBSS/AP-client-related options. The 4.4.302 radio-driver ABI, virtual BSS
behavior, client isolation and recovery after restart still need source and
runtime probes.

## 4. Existing platform reuse and required adaptations

The repository already has an MT7620 Linux 4.4.302 path used by other
candidates. Reuse its platform-level pieces only after separating them from
Mi Mini-specific hardware assumptions.

| Area | Preparation required |
| --- | --- |
| CPU / SoC | MT7620N single-core Kconfig selection; verify all required options survive Kconfig |
| SPI / flash | MT7620 SPI controller, 16 MiB SPI NOR, image format and partition limit |
| Ethernet | MT7620 embedded switch; validate WAN/LAN port ordering and link mode |
| Wi-Fi | RT2860V2 2.4 GHz only; no MT7612E/5 GHz module |
| USB | EHCI/OHCI USB 2.0 host; one physical port |
| GPIO | Board-specific Reset/WPS and LED mapping with correct polarity |
| Factory | Preserve EEPROM calibration and MAC data; validate all read offsets |
| WebUI | Hide/disable 5 GHz-only controls; do not expose dual-band steering |
| Services | Start with Standard; check flash headroom before selecting VPN, proxy and USB/IP services |

A separate 2.4 GHz IoT BSS may be technically possible because the donor enables
RT2860V2 MBSS, but this does not prove that the current Builder IoT isolation
implementation works with that driver. Treat IoT as a probe, not an available
profile. SQM/CAKE, WireGuard and AmneziaWG must be measured against the 600 MHz
single-core CPU and 64 MiB RAM; no throughput claim is made.

Band Steering between 2.4 and 5 GHz is not applicable to this single-band
hardware. Same-band client steering or 802.11k/v/r support, if considered,
requires a separate capability audit and must not be labelled dual-band
steering.

## 5. Historical driver and hardware fixes to audit

The Padavan change history has RT-N14U-specific fixes for MT7620 FrameEngine
hangs on chip revision 0203, Ethernet link-mode control, switch initialization,
USB hangs with FullSpeed devices, and CPU PLL/system-clock drift. Audit the
pinned Linux 4.4.302 base and retained patches for equivalent fixes before
assuming that a successful kernel compile is sufficient.

## 6. Proposed implementation sequence

1. Keep this board in `development_boards`; do not add it to build-enabled
   `boards` or the firmware bundle.
2. Resolve the 16 MiB flash-map disagreement and record the exact image limit.
3. Reconcile Factory/EEPROM/MAC handling and GPIO/LED numbering.
4. Add an MT7620N single-band radio mode without Mi Mini 5 GHz assumptions.
5. Prepare a board DTS and board profile from the pinned donor, with explicit
   source hashes and a model-specific image verifier.
6. Build a minimal Standard probe and validate kernel, DTB, radio module,
   uImage header, CRC, ROMFS and image-size boundary in CI.
7. Only after the Standard probe is clean, investigate SQM and 2.4 GHz IoT.
   Keep dual-band Band Steering out of the feature set.
8. Admit the board to normal Builder selection only after complete profile,
   service, packaging and documentation gates pass.

## 7. Physical acceptance boundary

No RT-N14U is available for this work. Therefore the following remain
unverified: exact retail revision, serial console, boot log, stock U-Boot
acceptance, TFTP/ASUS Restoration recovery, flash partition table, GPIO
polarity, radio calibration, Ethernet port mapping, USB operation, Wi-Fi
stability, service runtime and thermal/performance behavior.

Any future CI image must be labelled:

**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

## References

- [Pinned Padavan-NG donor directory](https://github.com/nilabsent/padavan-ng/tree/14e4fac1ca24ab15278378d3e994db82fc9bcdda/trunk/configs/boards/ASUS/RT-N14U)
- [OpenWrt RT-N14U C1 device tree](https://git.openwrt.org/openwrt/openwrt/tree/target/linux/ramips/dts/mt7620n_asus_rt-n14u.dts)
- [OpenWrt RT-N14U device data](https://aparcar.org/openwrt-devices/devices/asus_rt-n14u_c1/)
- [ASUS RT-N14U user manual](https://dlcdnets.asus.com/pub/ASUS/wireless/RT-N14U/E7879_RT_N14U_Manual_English.pdf)
- [Padavan RT-N14U-specific change history](https://github.com/gzenux/padavan/blob/master/changes.eng.txt)
- [OpenWrt firmware selector](https://firmware-selector.openwrt.org/?id=asus_rt-n14u)
