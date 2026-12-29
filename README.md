# Padavan Classic Builder

Padavan Classic router firmware based on [vipshmily/padavan-4.4](https://github.com/vipshmily/padavan-4.4), with components from [nilabsent/padavan-ng](https://github.com/nilabsent/padavan-ng). [Original Padavan project](https://bitbucket.org/padavan/rt-n56u).

[Builder quick start](builder/README.md) · [Project status](PROJECT-STATUS.md)

## Build your firmware

1. Open [Padavan Classic Builder](https://github.com/Andrzej1973/padavan-classic-builder/actions/workflows/padavan-classic-builder.yml) and select **Run workflow**.
2. Open the router list below, enter its Builder ID and select one supported profile or **All**.
3. Download the Builder artifact from the completed run. The inner ZIP includes the firmware, instructions, manifest and checksums.

## Routers

<details>
<summary>Show router models and profile IDs</summary>

<!-- BEGIN GENERATED BOARD CATALOG -->
| Model | Builder ID | Profiles | Linux |
| --- | --- | --- | --- |
| YOUHUA WR1200JS | `wr1200js` | [Standard](docs/ROUTER-PROFILES.md#wr1200js-standard), [SQM](docs/ROUTER-PROFILES.md#wr1200js-sqm), [IoT](docs/ROUTER-PROFILES.md#wr1200js-iot) | 4.4.302 |
| Xiaomi Mi WiFi Mini (R1CM) | `mi-mini` | [Standard](docs/ROUTER-PROFILES.md#mi-mini-standard), [SQM](docs/ROUTER-PROFILES.md#mi-mini-sqm); [Release #101](https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/mi-mini-r1cm-build101) | 4.4.302 |
| Xiaomi Mi Router 4 (R4) | `mi-4` | [Standard](docs/ROUTER-PROFILES.md#mi-4-standard), [SQM](docs/ROUTER-PROFILES.md#mi-4-sqm), [IoT](docs/ROUTER-PROFILES.md#mi-4-iot) | 4.4.302 |
| ASUS RT-AC1200GU | `rt-ac1200gu` | [Standard](docs/ROUTER-PROFILES.md#rt-ac1200gu-standard), [SQM](docs/ROUTER-PROFILES.md#rt-ac1200gu-sqm), [IoT](docs/ROUTER-PROFILES.md#rt-ac1200gu-iot) | 4.4.302 |
| SNR-CPE-ME1 | `snr-me1` | [Standard](docs/ROUTER-PROFILES.md#snr-me1-standard), [SQM](docs/ROUTER-PROFILES.md#snr-me1-sqm), [IoT](docs/ROUTER-PROFILES.md#snr-me1-iot) | 4.4.302 |
| Xiaomi Mi Router 3G v2 | `mi-r3gv2` | [Standard](docs/ROUTER-PROFILES.md#mi-r3gv2-standard), [SQM](docs/ROUTER-PROFILES.md#mi-r3gv2-sqm), [IoT](docs/ROUTER-PROFILES.md#mi-r3gv2-iot) | 4.4.302 |
| Xiaomi Mi Router 3G | `mi-r3g` | [Standard](docs/ROUTER-PROFILES.md#mi-r3g-standard), [SQM](docs/ROUTER-PROFILES.md#mi-r3g-sqm), [IoT](docs/ROUTER-PROFILES.md#mi-r3g-iot) | 4.4.302 |
| Lenovo Newifi D1 | `newifi` | [Standard](docs/ROUTER-PROFILES.md#newifi-standard), [SQM](docs/ROUTER-PROFILES.md#newifi-sqm), [IoT](docs/ROUTER-PROFILES.md#newifi-iot) | 4.4.302 |
| D-Team Newifi D2 | `newifi3` | [Standard](docs/ROUTER-PROFILES.md#newifi3-standard), [SQM](docs/ROUTER-PROFILES.md#newifi3-sqm), [IoT](docs/ROUTER-PROFILES.md#newifi3-iot) | 4.4.302 |
| TOTOLINK A3004NS | `a3004ns` | [Standard](docs/ROUTER-PROFILES.md#a3004ns-standard), [SQM](docs/ROUTER-PROFILES.md#a3004ns-sqm), [IoT](docs/ROUTER-PROFILES.md#a3004ns-iot) | 4.4.302 |
| Lenovo Newifi Mini (Y1) | `newifi-mini` | [Standard](docs/ROUTER-PROFILES.md#newifi-mini-standard), [SQM](docs/ROUTER-PROFILES.md#newifi-mini-sqm); [CI verified](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/51677130474) | 4.4.302 |
| Xiaomi Mi Router 3 (SPI) | `mi-3-spi` | [Standard](docs/ROUTER-PROFILES.md#mi-3-spi-standard), [SQM](docs/ROUTER-PROFILES.md#mi-3-spi-sqm) | 4.4.302 |
| Xiaomi Mi Router 3 | `mi-3` | [Standard](docs/ROUTER-PROFILES.md#mi-3-standard), [SQM](docs/ROUTER-PROFILES.md#mi-3-sqm) | 4.4.302 |
| ASUS RT-N56U A1 | `rt-n56u` | [Standard](docs/ROUTER-PROFILES.md#rt-n56u-standard) | 4.4.302 |
| ASUS RT-N56U B1 | `rt-n56ub1` | [Standard](docs/ROUTER-PROFILES.md#rt-n56ub1-standard), [SQM](docs/ROUTER-PROFILES.md#rt-n56ub1-sqm), [IoT](docs/ROUTER-PROFILES.md#rt-n56ub1-iot) | 4.4.302 |

**Xiaomi Mi Router 4C (MT7628AN)** — Linux 4.4.302 port in development. [Port status](docs/MI-4C-PORT.md).
<!-- END GENERATED BOARD CATALOG -->

</details>

All listed models target Linux 4.4.302. See the
[kernel port evidence](overlay/padavan-4.4/ports/linux-4.4.302/README.md) for verification details.

All firmware workflows now use the pinned
[MIPS SSP toolchain](https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/toolchain-source-ssp-v1).
The published packages are
[WR1200JS build #56](https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/wr1200js-classic-build56)
with Standard, SQM and IoT images and
[Mi Mini build #101](https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/mi-mini-r1cm-build101)
with Standard and SQM images. Both use Linux 4.4.302. WR1200JS #56 was partially verified on a physical
router (boot, Classic WebUI and WG2 IPv4 full tunnel). Mi Mini #101 has
not been tested on hardware.

For several boards in one run, use the
[all-board package workflow](.github/workflows/router-firmware-bundle.yml).
Download firmware artifacts before their three-day retention expires.

## Documentation

[Build in a fork](docs/BUILD-SYSTEM.md#build-in-a-fork) · [Firmware development and porting policy](docs/FIRMWARE-DEVELOPMENT-AND-PORTING.md) · [Porting queue](docs/POTENTIAL-FIRMWARE-RECIPIENTS.md) · [Prepare package archives offline](docs/BUILD-SYSTEM.md#prepare-package-archives-offline) · [Documentation index](docs/README.md) · [Project status](docs/PROJECT-STATUS.md) · [Board catalog](boards.json) · [Changelog](CHANGELOG.md)
