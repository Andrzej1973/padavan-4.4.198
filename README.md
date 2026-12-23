# Padavan 4.4.198

Padavan Classic router firmware based on [vipshmily/padavan-4.4](https://github.com/vipshmily/padavan-4.4), with components from [nilabsent/padavan-ng](https://github.com/nilabsent/padavan-ng). [Original Padavan project](https://bitbucket.org/padavan/rt-n56u).

## Routers

All firmware workflows now use the pinned
[MIPS SSP toolchain](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/toolchain-source-ssp-v1).
Previously published firmware packages that predate this toolchain are listed
as earlier builds until their replacements pass the main bundle.

- **YOUHUA WR1200JS** — [Stable release, build #39](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/wr1200js-classic-build39). Replacement build #50 uses the current toolchain and will be marked not tested on hardware until its updated software is accepted on the router. · [Profiles and installation](docs/BUILD-SYSTEM.md#wr1200js-profiles) · [Setup guide](docs/setup/WR1200JS.md).
- **Xiaomi Mi WiFi Mini (R1CM)** — [Earlier prerelease, build #92](https://github.com/Andrzej1973/padavan-4.4.198/releases/tag/mi-mini-r1cm-build92), built before the current toolchain. Replacement build pending. Not tested on hardware.
- **Xiaomi Mi Router 4 (R4)** — Three-profile release package pending. Band Steering image checks are in place. Not tested on hardware.
- **ASUS RT-AC1200GU** — No public release yet. All three profiles and the package passed in [main bundle run #51329192536](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51329192536) with the current SSP toolchain. Publication waits for the full board bundle. [Port status](docs/RT-AC1200GU-PORT.md). Not tested on hardware.
- **SNR-CPE-ME1** — No public release yet. [Port status](docs/SNR-ME1-PORT.md). Not tested on hardware.
- **Xiaomi Mi Router 3G v2** — No public release yet. [Port requirements](docs/MI-R3GV2-PORT.md). Not tested on hardware.

## Documentation

[Build in a fork](docs/BUILD-SYSTEM.md#build-in-a-fork) · [Prepare package archives offline](docs/BUILD-SYSTEM.md#prepare-package-archives-offline) · [Documentation index](docs/README.md) · [Project status](docs/PROJECT-STATUS.md) · [Board catalog](boards.json) · [Changelog](CHANGELOG.md)
