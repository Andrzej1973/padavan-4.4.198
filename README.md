# Padavan Classic Builder

Padavan Classic router firmware based on [vipshmily/padavan-4.4](https://github.com/vipshmily/padavan-4.4), with components from [nilabsent/padavan-ng](https://github.com/nilabsent/padavan-ng). [Original Padavan project](https://bitbucket.org/padavan/rt-n56u).

[Builder quick start](builder/README.md) · [Project status](PROJECT-STATUS.md)

## Build your firmware

1. Open [Padavan Classic Builder](https://github.com/Andrzej1973/padavan-classic-builder/actions/workflows/padavan-classic-builder.yml) and select **Run workflow**.
2. Enter the model ID from the table and select one supported profile or **All**.
3. Download the Builder artifact from the completed run. The inner ZIP includes the firmware, instructions, manifest and checksums.

## Routers

<!-- BEGIN GENERATED BOARD CATALOG -->
| Model | Builder ID | Profiles | Linux |
| --- | --- | --- | --- |
| YOUHUA WR1200JS | `wr1200js` | Standard, SQM, IoT | 4.4.302 |
| Xiaomi Mi Mini | `mi-mini` | Standard, SQM | 4.4.302 |
| Xiaomi Mi Router 4 (R4) | `mi-4` | Standard, SQM, IoT | 4.4.198 |
| ASUS RT-AC1200GU | `rt-ac1200gu` | Standard, SQM, IoT | 4.4.302 |
| SNR-CPE-ME1 | `snr-me1` | Standard, SQM, IoT | 4.4.302 |
| Xiaomi Mi Router 3G v2 | `mi-r3gv2` | Standard, SQM, IoT | 4.4.302 |
| Xiaomi Mi Router 3G | `mi-r3g` | Standard, SQM, IoT | 4.4.302 |
| Lenovo Newifi D1 | `newifi` | Standard, SQM, IoT | 4.4.198 |
| D-Team Newifi D2 | `newifi3` | Standard, SQM, IoT | 4.4.198 |
| TOTOLINK A3004NS | `a3004ns` | Standard, SQM, IoT | 4.4.302 |
| Lenovo Newifi Mini | `newifi-mini` | Standard, SQM | 4.4.198 |
| Xiaomi Mi Router 3 (SPI) | `mi-3-spi` | Standard, SQM | 4.4.198 |
| Xiaomi Mi Router 3 | `mi-3` | Standard, SQM | 4.4.198 |
| ASUS RT-N56U A1 | `rt-n56u` | Standard | 4.4.302 |
| ASUS RT-N56U B1 | `rt-n56ub1` | Standard, SQM, IoT | 4.4.302 |
<!-- END GENERATED BOARD CATALOG -->

Linux 4.4.302 is the target kernel. The table shows each model's build
configuration. See the [kernel port evidence](overlay/padavan-4.4/ports/linux-4.4.302/README.md)
for verification details.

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

## Ubuntu build-host packages

For Ubuntu 22.04 or 24.04, the host dependencies used by the firmware build
workflow can be installed with:

```sh
sudo apt-get update
sudo apt-get install --no-install-recommends -y \
  autoconf automake autopoint cmake bison build-essential flex \
  gawk gettext git gperf libtool libtool-bin pkg-config fakeroot \
  kmod cpio texinfo help2man libncurses-dev zlib1g-dev \
  libsqlite3-dev gcc-multilib curl dos2unix unzip wget xxd \
  libltdl-dev libgcrypt20-dev libgmp-dev libmpfr-dev \
  libarchive-tools libblkid-dev python3-docutils ccache \
  squashfs-tools qemu-user-static dnsutils iptables proot
```

These packages prepare the Ubuntu host. Full local cross-compilation also
requires the pinned SDK, donor source and SSP toolchain. The complete local
build process has not been verified. Full firmware builds currently run in
GitHub Actions.

## Documentation

[Build in a fork](docs/BUILD-SYSTEM.md#build-in-a-fork) · [Firmware development and porting policy](docs/FIRMWARE-DEVELOPMENT-AND-PORTING.md) · [Porting queue](docs/POTENTIAL-FIRMWARE-RECIPIENTS.md) · [Prepare package archives offline](docs/BUILD-SYSTEM.md#prepare-package-archives-offline) · [Documentation index](docs/README.md) · [Project status](docs/PROJECT-STATUS.md) · [Board catalog](boards.json) · [Changelog](CHANGELOG.md)
