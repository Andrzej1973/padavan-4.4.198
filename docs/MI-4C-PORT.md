# Xiaomi Mi Router 4C on Padavan Classic

The current branch targets a compile-only Linux 4.4.302 kernel and DTB
for Xiaomi Mi Router 4C (MT7628AN, 64 MiB DDR2, 16 MiB SPI NOR).
The probe is a kernel integration milestone and has no flash installer,
root filesystem or router profiles. Keep it outside the Builder matrix.

## Board contract

- One integrated 2.4 GHz radio, two 100 Mb/s LAN sockets and one
  100 Mb/s WAN socket. There is no 5 GHz radio or USB port. The target
  Classic configuration needs to hide dual-band steering and USB controls.
- The [OpenWrt 24.10 board DTS](https://github.com/openwrt/openwrt/blob/v24.10.0/target/linux/ramips/dts/mt7628an_xiaomi_mi-router-4c.dts)
  and its [shared Xiaomi layout](https://github.com/openwrt/openwrt/blob/v24.10.0/target/linux/ramips/dts/mt7628an_xiaomi_mi-router-4.dtsi)
  document the calibration partition at `0x30000`, Ethernet MAC
  at factory offset `0x28` and radio EEPROM at factory offset `0x00`.
- The probe describes the firmware window from `0x160000` through the end
  of flash, matching the OpenWrt and repository Xiaomi U-Boot references.
  All partitions are read-only in the probe. The alternative Padavan
  layout starts firmware at `0x50000` and moves the factory partition
  to `0x40000`. It requires an independent loader and layout validation.
- Reset GPIO 38 and the power LEDs on GPIOs 11 and 44 are corroborated
  by both references. The probe describes Reset as an active-low polled
  input and the two power LEDs as active-low GPIO outputs. Classic's
  reset actions still need userspace integration. The WAN indicator has
  conflicting GPIO evidence and is omitted pending verification.

## Breed flash-layout candidate

The kernel probe workflow also compiles a separate read-only Breed
candidate DTB. It maps the unclassified prefix at `0x0–0x3ffff` as
reserved, `Factory` at `0x40000–0x4ffff`, and the tentative firmware
window at `0x50000–0xffffff`. The WMAC EEPROM reference follows the
candidate Factory partition. The window is an address range for testing
the device tree. An exact Breed loader and its available write range
still need independent validation before selecting an image size or
attempting installation. The existing kernel probe links the OEM DTB.

## GitHub Actions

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
The full Classic firmware remains under development.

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

## Remaining integration

The Mi Mini recipe is a reference for the switch-to-userspace ABI, board
binding, kernel parity and image checks. The probe reuses the staged
RT3050/RT5350 Ethernet driver, with the MT7628 switch and Factory MAC
selected explicitly. The switch-to-userspace ABI, the WAN/LAN mapping on
hardware and the status of the reset and LED controls still need validation.
The Mi Mini MT7620A radio driver and
dual-band assumptions cannot be copied unchanged. The SDK includes
MT7628 source files but its active mt76x3 AP makefile lacks an MT7628
RBUS target. Its shared `rt_pci_rbus` files are selected under
`CONFIG_MT7603E_RTMP_PCI_SUPPORT`; there is no native RBUS entry point
in the mt76x3 Linux glue. The separate mt76x2 AP Makefile selects
`rbus_main_dev.o` for MT7620. That provides a reference for the
bus-registration boundary, while MT7628 still needs its own probe,
register resources and calibration wiring.

The pinned SDK also lacks the two headers included by
`mt76x3/chips/mt7628.c`: `mcu/mt7628_firmware.h` supplies the MCU
image and `eeprom/mt7628_e2p.h` supplies the default EEPROM image.
The AP Makefiles do not select `mt7628.o`. An RBUS-only Makefile change
would therefore expose missing build inputs. A native vendor-driver
build requires matching MT7628 firmware and a verified calibration
path for the board's Factory partition.

The next driver build needs to prove that the MT7628 chip implementation
is compiled with an integrated-bus entry point and can link with PCI
disabled. Keep the existing MT7603E PCI object selection intact.
Then wire the driver's Factory calibration into the board and validate radio
calibration, verify the Ethernet driver and WAN/LAN mapping, and bind
GPIO and flash persistence. Then build and verify Classic ROMFS and
the loader-compatible firmware image before enabling profiles.

## Local evidence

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
