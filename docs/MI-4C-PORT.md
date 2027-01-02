# Xiaomi Mi Router 4C on Padavan Classic

Port of Padavan Classic on Linux 4.4.302 to Xiaomi Mi Router 4C (R4CM:
MT7628AN, 64 MiB DDR2, 16 MiB SPI NOR).

**NOT TESTED ON HARDWARE.** The full Standard and SQM images are built and
checked in GitHub Actions, see [Evidence](#evidence). The board is in the
[Builder catalogue](../.internal/firmware/boards/boards.json); its images are
kept as Actions artifacts only. They are made for the stock Xiaomi bootloader.
Do not write them through Breed, see [Open questions](#open-questions).

## Current Builder and acceptance status — 2026-12-29

| Area | State |
| --- | --- |
| Builder admission | Enabled for Standard and SQM |
| Full images and Builder ZIP | CI-verified in [run #52545444969](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52545444969) |
| Bootloader compatibility | Stock Xiaomi bootloader and stock flash layout only |
| Physical device/runtime | Not tested |
| Breed | No installable image; candidate DTB is not a flashable image |

Builder admission therefore means that the stock-layout images passed the repository's build and image checks. It does not mean that the images have booted on a physical R4CM or are safe to install through Breed.

## Board contract

| Item | Value | Source |
| --- | --- | --- |
| Radio | one, 2.4 GHz, inside the SoC; EEPROM and calibration at Factory `0x0` | OpenWrt, Padavan 3.4 board profile |
| MAC addresses | LAN at Factory `0x28`; `rc` checks WAN at `0x22` and falls back to the LAN address; radio at `0x4`. Without a valid LAN address Ethernet starts with a random one | OpenWrt, SDK `rc` |
| Switch | 5 PHY inside the SoC; WAN on port 1, LAN1 on 4, LAN2 on 2, CPU on 6; ports 0 and 3 unused | OpenWrt, Padavan 3.4 board profile |
| Reset | GPIO 38, active low | both |
| LEDs | GPIO 44 yellow and GPIO 11 blue, active low | both |
| WAN indicator | the sources disagree, so it is not described | — |
| USB, 5 GHz | none | both |

The OpenWrt sources are the [24.10 board DTS](https://github.com/openwrt/openwrt/blob/v24.10.0/target/linux/ramips/dts/mt7628an_xiaomi_mi-router-4c.dts)
and its [shared Xiaomi layout](https://github.com/openwrt/openwrt/blob/v24.10.0/target/linux/ramips/dts/mt7628an_xiaomi_mi-router-4.dtsi).
The Padavan 3.4 profile, used only for these facts, is
[XIAOMI-U-Boot/MI-4C](../.internal/firmware/reference/boards/nilabsent-padavan-ng/trunk/configs/boards/XIAOMI-U-Boot/MI-4C).
No serial log or flash dump of a real router was available, so the board
revision and these values are not confirmed on a device.

### Flash layout

The image keeps the layout of the stock bootloader:

| Partition | Start | Size | Access |
| --- | ---: | ---: | --- |
| Bootloader | `0x0` | `0x20000` | read-only |
| Bootenv | `0x20000` | `0x10000` | read-only |
| Factory | `0x30000` | `0x10000` | read-only |
| Stock (crash, cfg_bak, overlay) | `0x40000` | `0x120000` | read-only |
| firmware | `0x160000` | `0xe50000` | writable, limit of the image |
| Config | `0xfb0000` | `0x10000` | writable, Padavan settings |
| Storage | `0xfc0000` | `0x40000` | writable, `/etc/storage` |

Config and Storage take the last `0x50000` bytes of the stock firmware area
`0x160000–0xffffff`, so nothing outside that area is written. The image check
reads the device tree and fails when another partition is writable.

## How the image is built

The board takes the WR1200JS recipe, like the other recipient boards. The
hardware half is in [tools/mt7628](../tools/mt7628):

| File | Purpose |
| --- | --- |
| `stage.py` | board files, device tree, Ethernet and radio drivers |
| `factory_read_only.py`, `factory-check` | the radio driver never writes Factory, with its host test |
| `kernel.py` | WR1200JS kernel options with the hardware exchanged, and the check of the effective options |
| `mt7628_esw.c`, `prepare-switch.py` | `/dev/mtk_esw` for `rc` and `httpd` on the RT3050 switch driver |
| `prepare-user.py` | Classic pages and settings reduced to this hardware |
| `image.sh` | swconfig and the VLAN plan in ROMFS; checks of the finished image |

**Radio.** The MediaTek MT7628 driver, AP version 4.1.0.0, is the factory
driver family that Padavan uses for this chip. The recipe fetches it from
[Plumbum-13/padavan-4.4-tplink](https://github.com/Plumbum-13/padavan-4.4-tplink)
at `d2e524049fa4c41f5c445d17eefc1d27ce65c6a1` and compares the Git trees of
both folders with [sources.lock.json](../.internal/firmware/dependencies/sources.lock.json).
Of its 374 files, 366 are identical to the driver of
[nilabsent/padavan-ng](https://github.com/nilabsent/padavan-ng/tree/d2c5846299949c57a4e867284069900b561dd2a4/trunk/proprietary/rt_wifi/rtsoc/4.1.X.X)
for Linux 3.4; 8 are adapted to Linux 4.4. The files carry the same Ralink and
MediaTek notices as the MT7603E and MT7612E drivers of the SDK; the driver is
not copied into this repository.

The pinned driver answers an empty, foreign or unreadable Factory with its
built-in default calibration, changes one byte of the MAC address and writes
the result to Factory. Private commands write Factory as well.
[factory_read_only.py](../tools/mt7628/factory_read_only.py) changes this for
every MT7628 board of the Builder: the radio uses the calibration of the unit
or stays off, and the driver has no call that writes Factory. Each build runs
the calibration code of the changed driver on the host with a good and three
bad partitions, and `image.sh` checks the finished module. A router without
valid calibration at the Factory offset of its layout therefore has no Wi-Fi;
restore its own calibration from its backup. Not tested on hardware.

**Flash chip.** The kernel lists the chips it knows. `stage.py` lets it also
start from an unlisted SPI NOR chip whose JEDEC ID gives 8 or 16 MiB, as Breed
and Padavan 3.4 do. The log then shows `unlisted 16 MiB chip` after the ID.

**Ethernet.** The frame engine and switch driver of LEDE 17.01, as in the
kernel probe and the MT7620 boards. The factory `raeth` driver of the 4.4 SDK
supports MT7621, MT7622, MT7623 and Leopard only and has no MT7628 port.

**Services.** Standard and SQM have the WR1200JS services. Differences:

- no 5 GHz pages, Band Steering, USB, storage or printers: the board has one
  radio and no USB port;
- the radio driver has 802.11k and 802.11r, but no 802.11v;
- the switch has no IPTV port, tagged WAN, hardware NAT, hardware IGMP
  snooping, jumbo frames, energy efficient Ethernet or storm limits in Mbit/s;
  the pages and `httpd` do not offer them;
- no IoT profile: it needs an MT7603E radio.

## Evidence

| Level | Result |
| --- | --- |
| Preparation of all recipient boards, 4C in the catalogue | passed, [run 52545437160](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52545437160) |
| Standard and SQM through Padavan Classic Builder, image checks, ZIP | passed, [run 52545444969](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52545444969) |
| Standard and SQM before the board entered the catalogue | passed, [run 52531119637](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52531119637) |
| Kernel probe with both device trees | passed, [run 52531118518](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52531118518) |
| Start, Ethernet, Wi-Fi and settings on a router | not tested |

The first two runs used revision `5413eecab45525369f69fff84aa14cd730d1433c`, the
other two `aca44623d35a655ee5c5bca4ed3a22f89cc798f2`; all of them Linux 4.4.302,
the pinned SSP toolchain and ccache. The Builder package is the artifact
`padavan-classic-builder-mi-4c-All`, kept until 2027-01-01. It holds
`MI-4C-Classic-All-build29.zip`, SHA-256
`c602e9aaf08cb508b41941308fdd6f535378e7c26802d4f28240318444cc4134`.

| Profile | Image, bytes | Free of 15,007,744 | SHA-256 of the TRX |
| --- | ---: | ---: | --- |
| Standard | 11,227,162 | 3,780,582 | `56ea89cf956194a25cb1a9ccd2932e8796515543d40e43286b06124a727b2087` |
| SQM | 11,262,104 | 3,745,640 | `25faadc9f587e58f6e70726fcd46e650b61f2fb99761f39b99c57e106591881d` |

The workflow checks the effective kernel options, the device tree and its
writable partitions, the services and pages in ROMFS, the absence of Band
Steering, 5 GHz pages and USB, the image format and the size limit. The
downloaded ZIP was checked again outside the workflow: all 20 entries of
`SHA256SUMS` match, the header and payload CRC of both images are valid, and
the headers name `MI-4C` with load address `0x80000000`.

## Open questions

- Hardware: start from the stock bootloader, WAN and LAN sockets, MAC
  addresses, radio calibration, LEDs, Reset and saving of settings.
- The WAN indicator GPIO, and a serial log with the board revision and the
  stock partition map.
- Breed: the supplied file is a repack for another model, Mi Router 4A. Breed
  starts firmware at `0x30000–0x60000`, not at the `0x160000` of this image, so
  it needs a separate image and a loader confirmed on R4CM. See the
  [Breed notes](MI-4C-BREED.md#static-contents-of-the-xiaomi-named-file).

## Breed flash-layout candidate

The kernel probe workflow also compiles a separate read-only Breed
candidate DTB. It maps the unclassified prefix at `0x0–0x3ffff` as
reserved, `Factory` at `0x40000–0x4ffff`, and the tentative firmware
window at `0x50000–0xffffff`. The WMAC EEPROM reference follows the
candidate Factory partition. The window is an address range for testing
the device tree. An exact Breed loader and its available write range
still need independent validation before selecting an image size or
attempting installation. The existing kernel probe links the OEM DTB.

## Earlier kernel probe

The probe came before the full image. It stays available for comparing the
stock-layout device tree with the Breed candidate.

The [Xiaomi Mi Router 4C kernel probe](../.github/workflows/mi-4c-kernel-probe.yml)
compiles the DTB and Ethernet objects and links `vmlinux` with the pinned
SSP toolchain and ccache. It checks the kernel's ELF architecture and
uploads the kernel, diagnostics and checksums as an Actions artifact.
The [initial compile-only run](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52259673540)
passed the DTB and Ethernet object checks.
The [first successful kernel link](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52261570944)
used revision `6b8fa6a04e43bffbbc2034e34fdc47d4e7905f65`. The downloaded
artifact passed all three SHA-256 checks for the DTB, Ethernet object
and ELF32 little-endian MIPS `vmlinux`. The kernel SHA-256 is
`c8b6af9068f90e93ca6516bd733ac018cb908f7834cec7ed755ea9da0275086c`.
The [GPIO controller run](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52262559306)
also linked the kernel and verified both GPIO banks in the compiled DTB.
This run predates the Reset, power LED and UART0 bindings.
The [UART0 build](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52263077363)
verified the console path, IRQ and register width along with the reset
and power LED bindings in the DTB. The [WMAC description build](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52263834680)
also verified the radio's MMIO range, IRQ and Factory EEPROM reference.
The WMAC node remains disabled during these kernel probes.

The workflow checks the codeload SDK archive before extraction. Its hash
is specific to the compressed archive format and separate from the
uncompressed Git snapshot recorded in `sources.lock.json`.
[Run 52264720085](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52264720085)
restored the pinned archive from cache, checked its SHA-256 and verified the
linked kernel's checksum.

## Optional local kernel build

Use a scratch extraction of the SDK at
`c25283e915a2a00a763774dd255b14aff997285e` and the repository's pinned
`toolchain-source-ssp-v1` compiler. From the repository root:

```sh
python3 tools/prepare-linux-4.4.302.py path/to/sdk
bash tools/mt7628/build-mi-4c-probe.sh path/to/sdk \
  path/to/toolchain/bin/mipsel-linux-uclibc-gcc path/to/new-probe-output
```

The script takes the WR1200JS kernel configuration and selects the
MT7620-family kernel support, whose SoC detection already recognizes
MT7628AN. It selects a board-specific built-in DTB and uses ccache when
installed. Set `MI4C_COMPILE_PROBE_ONLY=true` to build the DTB and Ethernet
objects without linking `vmlinux`. The preserved SDK and toolchain assets are build inputs.
The probe is never published as a GitHub Release.

## Earlier mt76 and hostapd evaluation

This route is superseded by the MediaTek driver. The notes and scripts stay as
evidence.

With the pinned SSP compiler and Linux 4.4.302, the compile-only run
produced a DTB and linked MIPS32 little-endian Ethernet objects. The
decoded DTB contains all seven read-only partitions, the firmware
window `0x160000 + 0xea0000`, and the documented switch masks
`0x3d` and `0x29`. Both files passed their generated SHA-256 checks.
This verifies the device-tree and Ethernet build inputs only.

The [LEDE 17.01.7 mt76 recipe](https://github.com/openwrt/openwrt/blob/v17.01.7/package/kernel/mt76/Makefile)
pins [mt76 e326bc2a](https://github.com/openwrt/mt76/tree/e326bc2ac4229220203c32e856dcb47d5ee5326d).
Its source has a platform match for `mediatek,mt7628-wmac` and separate
MT7628 E1/E2 firmware. It is an alternative for driver evaluation on
Linux 4.4. The LEDE recipe expects a mac80211 backport and uses nl80211.
The current Classic radio backend expects the vendor interface, so a
driver build alone would leave Wi-Fi configuration and runtime
integration incomplete.

The pinned SDK's `user/rc/net_wifi.c` controls vendor radio interfaces
and launches the Ralink AP authentication service. Its
`user/httpd/ralink.c` reads station tables through private Ralink ioctls.
The packaged `wpa_supplicant` is used by existing client-side
authentication and does not provide an AP service. An nl80211 port
requires an AP process and a board-specific path for applying Main/Guest
settings, attaching the interfaces to the appropriate bridges, and
reading station state in the Classic WebUI.

The pinned SDK contains the client-side wpa_supplicant 2.9 tree, with no
`hostapd` build target or bundled libnl development package. The
[upstream hostapd 2.11 archive](https://w1.fi/releases/hostapd-2.11.tar.gz)
was downloaded as a candidate. Its SHA-256 is
`2b3facb632fd4f65e32f4bf82a76b4b72c501f995a4f62e330219fe7aed1747a`.
The upstream defconfig enables `CONFIG_DRIVER_NL80211` and
`CONFIG_LIBNL32`. Cross-build the target netlink library before
hostapd and check the ROMFS dependency closure, size and AP control path
before adding it to a board profile.

[The AP service build](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52269053440)
produced the MIPS32 little-endian executables and both license notices.
All four downloaded payloads matched their SHA-256 manifest. Applying
the target toolchain's strip command to copies of those executables left
`hostapd` at 1,014,928 bytes and `hostapd_cli` at 76,312 bytes, before
ROMFS compression. Both require `libc.so.0` at runtime. AP startup,
Classic configuration and integration into a board image remain open.

The [first radio run](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52263970373)
identified a missing Linux bitfield header. With that header and the
Linux 4.4 band type, [run 52265183850](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52265183850)
compiled and checksummed `mt7603_soc.o`.

The kernel workflow's manual `radio_compile_probe` input now enables
cfg80211/mac80211, compiles the platform object first and then builds
`mt76.ko` and `mt7603e.ko` against the same kernel's exported symbols.
The ordinary kernel runs keep the radio probe disabled. The two
expected MCU files are `mt7628_e1.bin` and `mt7628_e2.bin` under
`/lib/firmware`. The current probe still leaves WMAC disabled in the DTB.

[The first full module run](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52265781588)
found API differences in the SDK wireless stack. They include
`max_tx_fragments`, TX A-MSDU and fragment-list capabilities,
`wiphy_read_of_freq_limits` and the four-argument NAPI receive call.
The [paired LEDE mac80211 recipe](https://github.com/openwrt/openwrt/blob/v17.01.7/package/kernel/mac80211/Makefile)
pins `compat-wireless-2017-01-31.tar.xz`. Its headers expose these APIs.
The [staging helper](../tools/mt7628/stage-mac80211-backport.sh) verifies
the recipe's archive hash before extraction. Building that stack and
linking the modules against it are verified separately.

[Run 52271297592](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52271297592)
compiled the wireless backport at revision
`5bddc4d323f81d3efe69f6f103e8d2acb796407e`. It includes the native
Linux 4.4 CCM provider and the netlink and MTU API adaptations.

Select both `backport_compile_probe` and `radio_compile_probe` to build
the MT7628 driver with the backport headers and symbol table from the
same kernel build. The [first combined run](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52280903245)
failed before producing radio modules. [Run 52308794439](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52308794439)
passed at `92eeb7a677b2b5e3bd8fdd7a36b6b70724f16354`. It verified the DTB,
module bindings and firmware names, and uploaded `mi-4c-radio-romfs-files`
with the modules and both MCU firmware files under their target paths.
The staging step now verifies each module's declared dependencies and
kernel release, and records the verified order in `/etc/mi-4c/modules.load`. This
list is included in `SHA256SUMS`. For the backport build the order is
compat, cfg80211, mac80211, mt76 and mt7603e. Validation against the
downloaded artifact from run 52308794439 accepted that sequence and
rejected a sequence that omitted the required backport modules.
[Run 52309867443](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52309867443)
repeats the combined check at `e1323e395aa20428c558f33bc1b9ededa2d3ac70`
after subsequent backport compatibility changes and passed.

The probe DTB leaves WMAC disabled and declares Factory offset zero in
`mediatek,mtd-eeprom`. The pinned driver's `mt76_get_of_eeprom()` resolves
the partition label and reads the EEPROM via MTD. The probe build now
requires a complete Factory read, the MT7628 EEPROM signature and a valid
radio MAC before accepting board calibration. It retains the upstream
OTP calibration overlay when OTP data is available. The source transform
was checked against the pinned driver. [Run 52310296964](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52310296964)
passed cross-compilation on `4504bab890`. Acceptance with real Factory
data remains open.

The development ROMFS inputs include `/sbin/load-mi-4c-radio`. It validates
the complete list for the running kernel before loading anything, skips
modules already loaded and stops on a load error. A host test with stubbed
module operations covered success, repeated loading, a missing module
and an invalid path. A board boot hook and Classic AP management still
need integration. The staged radio files have no on-device acceptance.

The combined kernel build enables WMAC in the board DTS before linking
`vmlinux`. CI checks that the verified DTB is embedded byte for byte in
the linked kernel and publishes the same DTB as `mi-4c-radio-dtb`. It
checks the read-only flash map, GPIO, UART, switch and Factory reference
in both modes. Standalone probes keep WMAC disabled. This change still
requires a combined CI run and does not provide a complete boot image.

Enable all three manual inputs (`radio_compile_probe`,
`backport_compile_probe` and `hostapd_compile_probe`) to assemble
`mi-4c-radio-ap-inputs`. The job takes the kernel, verified DTB, radio
modules, firmware, module loader, hostapd and notices from the same
workflow run. The tarball preserves executable modes and carries the
Git SHA, run identity and SHA-256 manifest. Local fixture checks covered
assembly, executable modes and rejection of an altered input. This
artifact supplies development inputs for ROMFS integration.

The staging tarball also includes `render-mi-4c-ap.sh`. This backend
adapter reads the Classic `rt_*` settings and renders Main AP settings
for nl80211 and the LAN bridge `br0`. It supports open and WPA2-Personal
AES configurations with a fixed 2.4 GHz channel. The calling service
must write stdout to a private configuration file and start hostapd only
on success. Exit 3 means the radio is disabled. Guest isolation,
automatic channel selection and Classic service lifecycle integration
are still open. Host tests using a stub NVRAM command covered valid
settings, radio OFF and rejected configurations.

[Combined run 52311592355](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52311592355)
cross-built hostapd and the kernel, but the DTB embedding gate failed.
The effective kernel config lacked BUILTIN_DTB, and the linked DTB
start and end addresses were equal. The SDK selects this hidden symbol
only for MT7621. The 4C recipe now selects it for MT7620/8 in the staged
SDK and verifies the effective config before compilation. A new
combined CI run must verify the linked kernel.

The development inputs include `apply-mi-4c-ap.sh` for the serialized
Classic radio lifecycle. It renders to a root-private file, loads the
radio modules, and applies the Main AP through a dedicated hostapd
control socket. Radio OFF stops that AP. Invalid settings leave the
running AP alone, and a startup failure attempts to restore the previous
configuration. A host test using stubbed NVRAM/daemon operations covered
configuration permissions, rejection, rollback and radio OFF. The
Classic boot and settings-apply hooks are staged in the 4C SDK. When no interface is passed, the script
loads the radio and selects the single Ethernet-type wireless interface
bound to the MT7628 platform driver. It refuses to guess when multiple
interfaces match. The radio OFF path takes the interface from the last
applied configuration. Host fixtures covered a renamed interface, an
unrelated adapter, a monitor interface, ambiguity and radio OFF.

[Combined run 52312270715](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52312270715)
passed kernel linking, the embedded radio-enabled DTB gate and hostapd
cross-compilation. Assembly stopped after verifying all input hashes:
staging named the loader `load-mi-4c-radio.sh`, while the runtime and
packager expect `load-mi-4c-radio`. Staging now installs that exact
path. A host test ran the staging and assembly workflow commands
together and verified the three executable helpers in the final tarball.

[Run 52313067989](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52313067989)
produced the combined inputs at `59d1bbd224`. The downloaded tarball
passed its checksum manifest and executable-mode checks.

The combined workflow now stages a 4C-specific Classic boot hook after
LAN setup and routes `restart_wifi_rt()` to the new Main AP backend.
The effective radio state can stop the AP without changing the saved
radio setting. Source checks passed against the pinned SDK files.
Cross-compiling the staged rc changes and validating them in the final
ROMFS remain open.

The combined CI workflow cross-compiles `rc.o` and `net_wifi.o` using
the SDK rc Makefile, the SSP compiler and ccache. It records MIPS ELF
headers, the matching `restart_wifi_rt` symbols, the backend path and
checksums in `mi-4c-classic-rc-diagnostics`. This gate covers the two
modified translation units. Linking the complete rc and integrating
the Classic ROMFS are separate steps.

Classic's `is_radio_on_rt()` now checks the Main AP through the
dedicated hostapd control socket. This gives the radio scheduler and
manual toggles the AP's actual enabled state even when the kernel
assigns an interface name different from the vendor Ralink defaults.
A host fixture covered enabled, disabled and missing control state.

[Run #79](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52316410707)
failed while compiling `rc.o`: the legacy Factory read lacked the
`flash_mtd.h` declaration and the development board header omitted
the 2.4 GHz transmit/receive stream counts. The staged source now
includes the SDK header and defines two streams in each direction per
[Xiaomi's 2×2 specification](https://www.mi.com/global/product/mi-router-4c/specs/).

[Combined run 52317666552](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52317666552)
passed all three jobs on `31fbee80e885c17e4ee9b0616e88294b12794a5d`.
The downloaded `mi-4c-classic-rc-diagnostics` artifact contains both
`rc.o` and `net_wifi.o` as little-endian MIPS ELF32 relocatable objects.
The run also produced `mi-4c-radio-ap-inputs` for ROMFS integration.

The next link check must build the SDK wireless-tools `libiw` and
`libshared` for the same target, then link the full `rc` with the
MT7628 switch configuration from the verified kernel. Keep the
development board header separate from a firmware board definition.
Validate the linked binary and its runtime dependencies before staging
it with the radio files and Classic WebUI. A bootloader-compatible
image and hardware runtime remain unverified.

The link-preparation probe now cross-builds `libshared.so` and the SDK
static Wireless Tools library `libiw.a`. It includes both libraries
in the checksum manifest alongside the two Classic rc objects. A local
compile and checksum check passed with the SSP toolchain.

An attempt to build the full SDK rc without legacy RAETH failed in
`net_lan.c`, which still expects SWAPI port, link and VLAN constants.
The 4C kernel uses the Mediatek switch driver and swconfig. The Mi Mini
switch adapter in `tools/mt7620/` is the Linux 4.4 reference for the
next step. Its port and VLAN mappings need independent 4C verification.

The wired topology is now explicit in
`tools/mt7628/configure-mi-4c-switch.sh`. The
[OpenWrt 24.10 board configuration](https://github.com/openwrt/openwrt/blob/v24.10.0/target/linux/ramips/mt76x8/base-files/etc/board.d/02_network)
maps WAN to switch port 1, LAN1 to port 4 and LAN2 to port 2. That
matches the active external ports in the probe DTB: its disable mask
`0x29` disables ports 0, 3 and 5. The Linux 4.4 switch driver registers
the `rt305x` alias and uses CPU port 6, tagged in both VLANs because
this switch sets egress tag mode per port. Classic should use `eth0.1`
for LAN and `eth0.2` for WAN after the helper applies and reads back the
topology. This is a fixed router topology for the development port.
Classic boot integration, switch status and port reassignment still
require an MT7628 backend and verification.

[Combined run 52319510818](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52319510818)
passed on `4bd3150064b045a5fa33f2fdb85ff52c6cc70293`, including the
Classic AP objects and their SDK link dependencies.

The combined ROMFS inputs now stage the switch helper with MIPS
`swconfig` and `libnl-tiny.so`. The build reuses the Mi Mini recipe
and its pinned OpenWrt commit `14fb5b4f15c2ea1d3e3912add38a4036088b93fa`.
The recipe checks the source archive digest before extracting and uses
ccache where available. A local SSP cross-build verified that both
ELFs target MIPS and that swconfig requires libnl-tiny and libc.
The combined workflow packages the GPL-2.0 and LGPL-2.1 license texts
and includes the switch files in its checksum manifest.

The staged Classic startup now calls the switch helper after loopback
setup and before bridge or WAN initialization. On error it logs and
returns before wired interfaces are brought up. The staged SDK names
the single MAC `eth0` and its LAN/WAN VLAN interfaces `eth0.1` and
`eth0.2`. A fresh local SSP compile of the two staged objects verified
the switch and AP helper paths. The full rc still needs an MT7628
switch backend for link status and the remaining legacy SWAPI calls.

[Combined run 52320327648](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52320327648)
passed on `589434f776edf521ac3693d96a1ab2d96397e7f8`. The downloaded
tarball passed every SHA-256 entry and preserved executable modes for
the switch helper and swconfig. This run predates the Classic boot hook.
The kernel recipe now explicitly enables and checks built-in SWCONFIG
and 802.1Q so that the boot hook can use both before LAN startup.

The switch helper also accepts `--link wan|lan1|lan2`. It returns
`up` or `down` only for a valid RT305x link report from the requested
physical port. A missing driver or malformed reply returns an error
instead of reporting a disconnected cable. Host fixtures covered both
link states, a mismatched port response and a failed swconfig command.
Classic's link monitor and WebUI still need to consume this backend.

Classic's staged `detect_link` now polls the RT305x ports from its
existing timer and retains the previous link state when a read fails.
The switch helper's `--link-exit` interface gives the monitor distinct
connected, disconnected and error results. The local SSP probe
cross-compiled `detect_link.o` and verified all five output checksums.
Other SWAPI callers, including WAN queries outside this monitor and the
per-port WebUI, still require integration.

[Combined run 52329914699](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52329914699)
passed with the built-in switch and 802.1Q gates. The staged
`get_wan_ether_link_direct()` now uses the same fixed WAN socket query
as the link monitor. Its callers retain the existing up/down/error
contract. The local SSP probe cross-compiled `net_wan.o` and
`detect_link.o`. Other SWAPI operations still need a backend before the
full Classic rc can link.

The SSP probe now cross-compiles `net_lan.o` with the development
board's three Ethernet sockets. The SDK ioctl header supplies constants
still referenced in Classic LAN configuration. The compile artifact
also records the undefined `phy_*` symbols from the LAN, WAN and link
monitor objects. The local probe found 16 calls to resolve across link
settings, VLANs, PHY power, IGMP, Ethernet options and storm control.
This list covers the three networking objects. The complete rc link
may reveal additional callers.

The staged Classic bridge startup now consumes the verified MT7628
VLAN topology. Router mode bridges only `eth0.1`; access-point mode
also bridges `eth0.2`, so the former WAN socket can serve the LAN.
The Main AP is still attached by hostapd through its separate backend.
A fresh SSP object build passed and the boot path no longer references
`phy_ports_power`. Live bridge behavior and the remaining switch
control operations still require verification.

Classic now checks the return values from the MT7628 VLAN and bridge
setup calls. If setup fails, startup takes the parent interface down,
logs the failure and exits before starting LAN or WAN services. The
staged rc and LAN objects cross-compiled against the pinned SDK.
Failure handling has not yet been exercised on the router.

Classic LAN restarts now cycle the MT7628 LAN PHYs through swconfig.
Router mode targets LAN1 and LAN2; AP mode also includes the former
WAN socket. The helper preserves previously disabled ports, verifies
the applied state and attempts recovery on error. Local fixtures
covered router-port scope and rollback after an apply failure. The
staged cross-build no longer references `phy_ports_lan_power`.

Classic's switch VLAN handler now reapplies the verified RT305x
topology. Its default WAN PVID comes from the fixed Mi Router 4C
contract (VLAN 2) rather than the vendor ioctl. This path does not
implement user-defined VLANs or WAN socket reassignment. The SSP
object probe resolved the PVID symbol and reported 11 remaining
switch dependencies after accounting for definitions in the staged
objects.

Classic multicast configuration now uses the Linux bridge for the
querier, snooping and software multicast-to-unicast setting. AP mode
applies multicast-to-unicast to both wired bridge VLANs. This does not
provide per-socket snooping for frames switched directly between LAN
sockets. The kernel recipe explicitly requires bridge IGMP snooping.
The SSP compile passed and the networking objects no longer reference
the two legacy IGMP switch calls.

The switch helper serializes VLAN updates and LAN PHY cycling because
swconfig stages both in shared driver state. Link reads remain
independent. Host fixtures covered rejection of a concurrent writer,
lock release and port recovery after an apply failure.

[Combined run 52331993021](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52331993021)
passed on `6fd6b42e01`. The updated Classic probe uses the SDK rc
Makefile object list to cross-compile the complete target. The
development board header supplies the advertised manufacturer and
model URLs and explicitly declares zero 5 GHz streams. A local
link attempt identified ten remaining switch symbols, including
`phy_status_port_bytes` used by Classic traffic accounting. All
rc translation units now compile with the development settings.

The development rc build now selects the SDK's `RSTATS_SKIP_ESW`
path. Classic collects interface counters from `/proc/net/dev`,
including WAN VLAN `eth0.2`, without probing the legacy switch
counter ioctl. Physical per-socket statistics still need an RT305x
backend. A fresh SSP compile verified that `rstats.o` has no
`phy_status_port_bytes` reference and that `libshared.so` includes
the WAN VLAN name. Nine unresolved switch dependencies remain.

Classic's explicit link settings apply action now supports automatic
link recovery and PHY power-off on the three MT7628 sockets through
swconfig. The helper verifies the driver state. Other fixed speed and
flow settings are reported as unsupported, and the WebUI still needs
to reflect these constraints. Local cross-compilation and host switch
fixtures passed. Eight unresolved switch functions remain at link time.

The development probe now links the Classic `rc` executable. The
local SSP build verified MIPS ELF, the uClibc interpreter, dynamic
dependencies and checksums. The RT305x driver does not implement the
vendor jumbo, Green Ethernet, EEE, per-class storm rate or explicit
MAC table flush interface. The development rc reports unavailable
configuration controls and relies on normal switch learning during WAN
restart. These limits still require WebUI gating. The linked binary is
an input to the Classic ROMFS and has not been booted on a router.

The combined development tarball now stages `/sbin/rc`,
`libshared.so` and the pinned SSP uClibc runtime with its notices.
Assembly checks the MIPS ELF headers, interpreter paths and dynamic
dependencies of Classic, hostapd and swconfig. A local assembly fixture
with a downloaded probe artifact verified integrity, including the
`ld-uClibc.so.1` loader alias required by libc. This remains a ROMFS
input bundle. The complete filesystem, init applets and firmware
container still require integration.

The development bundle preserves the applet links generated by the
SDK rc Makefile's ROMFS target. The build verifies the root init link,
network monitoring, firewall, statistics and 2.4 GHz restart entry
points. It also checks that the 5 GHz, legacy switch and USB modem
applets are absent. A local extraction verified that the links still
resolve to the packaged rc and retain their relative targets.

[Combined run 52333873087](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52333873087)
passed with the Classic applet archive. The next bundle also builds
the SDK BusyBox with the existing target configuration. It enables
`mktemp` for the AP helper and uses the existing preparation for
`readlink` and `od`. Local cross-build and extraction verified the
BusyBox shell, applet links, uClibc dependency and separate Classic
init. A bootable ROMFS still needs the SDK userspace services and a
compatible persistent NVRAM backend.


The linked kernel from run 52320327648 contains the SDK NVRAM driver,
and Classic init creates `/dev/nvram` at major 228. The driver expects
a writable Padavan partition called `Config`. The 4C DTS instead
protects the OEM `config` partition. To preserve it during bring-up,
the development recipe now starts with an empty RAM table and returns
`EROFS` for commits. The source check rejects flash read and write
calls in that driver. Combined CI verifies the resulting object
symbols. Settings persistence still needs a separately validated
storage layout.

## Using the Classic profiles

**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

These images target Xiaomi Mi Router 4C (R4CM) with 16 MiB flash and the stock
bootloader. Do not use them on Mi Router 4, 4A or 4Q. No image has been started
on a router and the stock bootloader has not been seen accepting it, so have an
SPI programmer or UART ready before trying.

- Before anything else save the whole flash, and separately **Bootloader**,
  **Bootenv** and **Factory**. Factory holds the calibration and the MAC
  addresses of this one router; keep the copy private and never use another
  router's copy.
- The image belongs at `0x160000`, the stock partition OS1. It must not touch
  `0x0–0x15ffff`. The largest accepted image is `0xe50000` (15 007 744) bytes;
  the area behind it holds the Padavan settings.
- The image is not for Breed or other loaders that start the firmware from
  `0x50000`.
- Standard provides the main and guest 2.4 GHz networks.
- SQM adds CAKE, which starts disabled by default.
- The router has no 5 GHz radio and no USB port, so Classic has no Band
  Steering, 5 GHz, printer or storage settings.
- Do not hold Reset while the router starts: the level at boot counts as
  released.

## First installation from Xiaomi firmware

**Hardware status: unverified for this Padavan image.** The Builder ZIP has a
Standard or SQM `.trx` for the Xiaomi Mi Router 4C **R4CM** stock flash
layout. There is no separate Xiaomi factory or recovery image in the package.
Renaming the TRX to `.bin` or `tp_recovery.bin` does not add a factory header
or establish compatibility with the Xiaomi updater or recovery mode.

The [upstream R4CM OpenWrt port](https://lists.infradead.org/pipermail/lede-commits/2020-November/008527.html)
documents first installation of its own image by writing the OEM firmware
partition `OS1` from the running system. That identifies a candidate target
for Padavan while retaining Xiaomi U-Boot. It does not validate our TRX or
the stock bootloader's behavior after that write.

### Before a first-install test

1. Confirm R4CM on the label and record the stock firmware and bootloader
   versions. Use wired Ethernet. Prepare the recovery method and matching OEM
   image for that exact revision. Preserve a verified full flash backup and
   the device-specific Factory/calibration data.
2. On the stock system, verify from the live partition map and boot log that
   `OS1` begins at `0x160000`. Confirm that the write and erase footprint
   preserves everything below that address. The Padavan TRX must be at most
   `0xe50000` bytes. The last `0x50000` bytes of the stock firmware area are
   reserved by this port for Padavan settings.
3. Extract the selected TRX from the Builder ZIP and verify its SHA-256 using
   the matching build evidence. Keep the vendor bootloader and calibration
   unchanged. The write procedure and first boot of this exact image still
   require controlled physical verification, with a working recovery path.
4. For acceptance, record the image SHA-256, boot log, successful reboot,
   Ethernet and Wi-Fi, MAC/calibration, and settings persistence. Verify that
   the documented recovery path restores the known-good OEM firmware.

For Breed, see [the separate compatibility notes](MI-4C-BREED.md).
