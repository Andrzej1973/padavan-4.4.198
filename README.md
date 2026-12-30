# Padavan Classic Builder

Padavan Classic firmware builds for admitted router targets, based on [Padavan Linux 4.4](https://github.com/vipshmily/padavan-4.4).

## Build

1. Open [GitHub Actions](.github/workflows/padavan-classic-builder.yml).
2. Select **Run workflow**, choose a router and build profile.
3. Download the firmware from the completed run's **Artifacts**.

<details>
<summary>CI-buildable router targets</summary>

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
| Xiaomi Mi Router 4C (R4CM) | `mi-4c` | [Standard](docs/ROUTER-PROFILES.md#mi-4c-standard), [SQM](docs/ROUTER-PROFILES.md#mi-4c-sqm); [CI verified](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52545444969) | 4.4.302 |
| TP-Link Archer C20 v4 | `archer-c20-v4` | [Standard](docs/ROUTER-PROFILES.md#archer-c20-v4-standard), [Performance](docs/ROUTER-PROFILES.md#archer-c20-v4-performance); [Previous CI image and ZIP verification](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52599537655) | 4.4.302 |
<!-- END GENERATED BOARD CATALOG -->
</details>

A successful CI image build does not by itself mean that a router has passed physical acceptance or that the image supports every bootloader. Check [project status](docs/PROJECT-STATUS.md) and the board-specific port notes before installation.

## Project

- [Build instructions](builder/README.md)
- [Firmware profiles](docs/ROUTER-PROFILES.md)
- [Documentation](docs/README.md)
- [Project status](docs/PROJECT-STATUS.md)

Builds are provided as workflow artifacts for local use. Firmware releases are not published automatically.
