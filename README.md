# Padavan 4.4.198

Padavan Classic router firmware based on [vipshmily/padavan-4.4](https://github.com/vipshmily/padavan-4.4), with components from [nilabsent/padavan-ng](https://github.com/nilabsent/padavan-ng). [Original Padavan project](https://bitbucket.org/padavan/rt-n56u).

## Routers

All firmware workflows now use the pinned
[MIPS SSP toolchain](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/toolchain-source-ssp-v1).
The published package is
[WR1200JS build #55](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/wr1200js-classic-build55):
Standard, SQM and IoT images, not tested on hardware. Mi Mini images are
published once the known defects of the board are fixed.

New firmware packages are generated only by a manual run of the
[Router firmware package bundle](.github/workflows/router-firmware-bundle.yml)
from `main`. Board-specific packagers create each ZIP; the workflow returns
them in the temporary `router-firmware-bundle` Actions artifact (three-day
retention). The workflow does not publish anything by itself.
Download and save the artifact before it expires.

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
- **Xiaomi Mi WiFi Mini (R1CM)** — Pre-releases #68 and #92 were removed on 2026-12-24: their kernel had no NAT and no USB power control, so router mode and the USB port did not work. The kernel is being repaired. [Port status](docs/mi-mini-port-status.md). Not tested on hardware.
- **Xiaomi Mi Router 4 (R4)** — Three-profile packager ZIP is part of the manual bundle. Band Steering and 802.11v image gates are in place. Not tested on hardware.
- **ASUS RT-AC1200GU** — Standard, SQM and IoT images and the board packager passed in [manual bundle run #43](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51606102163). Band Steering, USB/IP, WAN reassignment, 5 GHz 802.11v and shared-service image checks passed in all profiles. ZIP SHA-256 `46bdb64571cd851bad71175459f8ba1cabf37283d199796164406da54c4fa223`. The shared all-board artifact was withheld because other board jobs failed. [Port status](docs/RT-AC1200GU-PORT.md). Not tested on hardware.
- **SNR-CPE-ME1** — Standard, SQM and IoT images built from the WR1200JS recipe passed all image checks in [run #51646961856](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51646961856). [Port status](docs/SNR-ME1-PORT.md). Not tested on hardware.
- **Xiaomi Mi Router 3G v2** — Three profile jobs and the board packager passed in [manual bundle run #43](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51606102163). ZIP SHA-256 `793b6462a01c3e7cdf26325a3f0809549d8f6bbc97a6269c2cdc1744da289cfc`. USB/IP and USB printing are excluded because the donor profile specifies no USB port. [Port status](docs/MI-R3GV2-PORT.md). Not tested on hardware.

## Documentation

[Build in a fork](docs/BUILD-SYSTEM.md#build-in-a-fork) · [Firmware development and porting policy](docs/FIRMWARE-DEVELOPMENT-AND-PORTING.md) · [Porting queue](docs/POTENTIAL-FIRMWARE-RECIPIENTS.md) · [Prepare package archives offline](docs/BUILD-SYSTEM.md#prepare-package-archives-offline) · [Documentation index](docs/README.md) · [Project status](docs/PROJECT-STATUS.md) · [Board catalog](boards.json) · [Changelog](CHANGELOG.md)
