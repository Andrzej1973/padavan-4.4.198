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
| Lenovo Newifi D1 | `newifi` | Standard, SQM, IoT | 4.4.302 |
| D-Team Newifi D2 | `newifi3` | Standard, SQM, IoT | 4.4.198 |
| TOTOLINK A3004NS | `a3004ns` | Standard, SQM, IoT | 4.4.198 |
| Lenovo Newifi Mini | `newifi-mini` | Standard, SQM | 4.4.198 |
| Xiaomi Mi Router 3 (SPI) | `mi-3-spi` | Standard, SQM | 4.4.198 |
| Xiaomi Mi Router 3 | `mi-3` | Standard, SQM | 4.4.198 |
| ASUS RT-N56U A1 | `rt-n56u` | Standard | 4.4.302 |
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

- **YOUHUA WR1200JS** — Standard, SQM and IoT images come from the manual package workflow. Release #39 was removed on 2026-12-24: its kernel had no USB host driver, so the USB port did not work. The kernel now has the USB host drivers and the FAT, exFAT, ext4 and FUSE file systems. · [Profiles and installation](docs/BUILD-SYSTEM.md#wr1200js-profiles) · [Setup guide](docs/setup/WR1200JS.md).
- **Xiaomi Mi WiFi Mini (R1CM)** — [Release build #101](https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/mi-mini-r1cm-build101) with Standard and SQM images, built from the WR1200JS recipe. Works as a Wi-Fi repeater or as a router. [Port status and limits](docs/MI-MINI-PORT.md). Not tested on hardware.
- **Newifi Mini, Xiaomi Mi Router 3 (SPI) and Xiaomi Mi Router 3 (NAND)** — Standard and SQM images passed all image checks. [Newifi Mini](docs/NEWIFI-MINI-PORT.md) · [Mi Router 3 SPI](docs/MI-3-SPI-PORT.md) · [Mi Router 3 NAND](docs/MI-3-PORT.md). Not tested on hardware.
- **Xiaomi Mi Router 3G, Lenovo Newifi D1, D-Team Newifi D2 and TOTOLINK A3004NS** — Standard, SQM and IoT images passed all image checks. [Image list](docs/evidence/RECIPIENT-BOARDS-2026-12-25.md). Not tested on hardware.
- **Xiaomi Mi Router 4 (R4)** — Three-profile packager ZIP is part of the manual bundle. Band Steering and 802.11v image gates are in place. Not tested on hardware.
- **ASUS RT-AC1200GU** — Standard, SQM and IoT images and the board packager passed in [manual bundle run #43](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/51606102163). Band Steering, USB/IP, WAN reassignment, 5 GHz 802.11v and shared-service image checks passed in all profiles. ZIP SHA-256 `46bdb64571cd851bad71175459f8ba1cabf37283d199796164406da54c4fa223`. The shared all-board artifact was withheld because other board jobs failed. [Port status](docs/RT-AC1200GU-PORT.md). Not tested on hardware.
- **SNR-CPE-ME1** — Standard, SQM and IoT images built from the WR1200JS recipe passed all image checks in [run #51646961856](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/51646961856). [Port status](docs/SNR-ME1-PORT.md). Not tested on hardware.
- **Xiaomi Mi Router 3G v2** — Three profile jobs and the board packager passed in [manual bundle run #43](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/51606102163). ZIP SHA-256 `793b6462a01c3e7cdf26325a3f0809549d8f6bbc97a6269c2cdc1744da289cfc`. USB/IP and USB printing are excluded because the donor profile specifies no USB port. [Port status](docs/MI-R3GV2-PORT.md). Not tested on hardware.
- **ASUS RT-N56U A1** — One Standard image with a reduced set of services for the 8 MiB flash passed all image checks in [run #52164896204](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52164896204). Revision B1 needs another image. [Port status and limits](docs/RT-N56U-A1-PORT.md). Not tested on hardware.

## Documentation

[Build in a fork](docs/BUILD-SYSTEM.md#build-in-a-fork) · [Firmware development and porting policy](docs/FIRMWARE-DEVELOPMENT-AND-PORTING.md) · [Porting queue](docs/POTENTIAL-FIRMWARE-RECIPIENTS.md) · [Prepare package archives offline](docs/BUILD-SYSTEM.md#prepare-package-archives-offline) · [Documentation index](docs/README.md) · [Project status](docs/PROJECT-STATUS.md) · [Board catalog](boards.json) · [Changelog](CHANGELOG.md)
