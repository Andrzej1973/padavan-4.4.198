# Mi Mini port status

Since 24 December 2026 Mi Mini is built from the WR1200JS recipe. The
[current port description](MI-MINI-PORT.md) lists the hardware support, the
differences from WR1200JS and the installation notes; the
[project status](PROJECT-STATUS.md) lists the builds.

The dated sections below are history. They describe the separate Mi Mini
workflows and packagers, which no longer exist.

## Active owner scope — resumed 2026-12-13

The owner explicitly resumed the Mi Mini R1CM development goal. This scope
supersedes the November 2026 deferral recorded below and applies only to Xiaomi
Mi Mini. Required work includes Classic WebUI and router mode, a selectable
2.4/5 GHz cross-band repeater, WAN/LAN reassignment and all LAN jacks in repeater
mode, Band Steering, per-band 802.11k/v/r verification, USB RAW/LPR printing,
Windows USB/IP compatibility research, compatible board features, and a verified
R1CM-sized TRX with ROMFS and SHA-256. CI evidence and physical acceptance remain
separate. No router was flashed or changed in this work.

## Current shared-update status — 2026-12-24

Build #92 is a historical image built before the pinned SSP toolchain. The current local workflow adds the shared OpenSSL, curl, Inadyn and Dropbear versions, Zapret2 1.0.9 and final-ROMFS service-version and 5 GHz WNM reports. The Mi Mini packager requires those reports and records the compiler receipt. No new full image has been built from these latest branch changes. Band Steering and per-radio 802.11k/v/r were already present in build #92 and are retained.

## Manual bundle #43 finding — 2026-12-24

The manual bundle on `main` at `e069f02921055d43da53232da66d9a07439858d1` selects all six configured boards. Mi Mini compiled its radio probe and saved ccache, then its diagnostic ROMFS job failed because `CONFIG_FIRMWARE_INCLUDE_IPSET=y` but `Advanced_Services_IPSet.asp` had not been staged before the unified-navigation image check. The fix stages the existing Classic IPSet integration before navigation and verifies the packaged IPSet binary, controls, handlers, startup hook and default-OFF state. This change is on `codex/mi-mini-ipset-romfs`; a fresh main image check is still required. No physical device was changed.

CI #29 on `d6ad46210e8c5370fea68f90b6c72df5dee6afa6` compiled and staged the
kernel successfully, then failed while building IPSET for the ROMFS. Its
`mi-mini-radio-compile-probe` artifact confirms `CONFIG_NETFILTER=y` but no
`CONFIG_NETFILTER_NETLINK`; ipset-7.17 stopped at its explicit missing-netlink
error. The follow-up now selects and asserts that kernel symbol while keeping
IPSET enabled in the Mi Mini profile.

Automatic CI #30 on `56a011754b1209d6d55daa5ef93a64b00cb40cee` exercised the
new push trigger and got past IPSET, but failed compiling Classic HTTPD:
`web_ex.c` referenced `has_switch_type` without declaring it. The compile command also lacked `USE_MTK_ESW` and `CONFIG_RALINK_MT7620`;
pinned `web_ex.c` declares `has_switch_type` only inside the switch-type
preprocessor branches and assigns MT7620A type 12 when both are present
([source](https://github.com/vipshmily/padavan-4.4/blob/c25283e915a2a00a763774dd255b14aff997285e/trunk/user/httpd/web_ex.c#L2683-L2694)).
It also built with `BOARD_2G_IN_SOC=0`, `BOARD_5G_IN_SOC=0`,
`BOARD_HAS_2G_RADIO=0`, and `BOARD_HAS_5G_RADIO=0`. In the pinned `boards.mk`,
`CONFIG_FIRST_IF_NONE` leaves radio capability macros off unless a board
explicitly overrides them; RC compiles its 5 GHz path only when the 5 GHz radio
flag is set ([boards.mk](https://github.com/vipshmily/padavan-4.4/blob/c25283e915a2a00a763774dd255b14aff997285e/trunk/user/shared/boards.mk),
[RC Makefile](https://github.com/vipshmily/padavan-4.4/blob/c25283e915a2a00a763774dd255b14aff997285e/trunk/user/rc/Makefile#L120-L125)).
The public R1CM DTS describes an integrated 2.4 GHz WMAC and separate PCIe 5 GHz
radio ([OpenWrt DTS](https://raw.githubusercontent.com/openwrt/openwrt/v24.10.0/target/linux/ramips/dts/mt7620a_xiaomi_miwifi-mini.dts#L161-L180)).
The staging script now overrides the SoC/radio-capability values for the
legacy RT2860V2_AP plus MT7612E layout, as well as defining switch flags. The
workflow checks both the staged profile and actual compiler flags.

Run #31 at `36da8109d51a59269f2cc36b4f5047e827d5d731` confirms ccache is
active: the kernel phase recorded 709 cache hits of 3,394 primary lookups
(20.89%), 2,685 misses, and the cache-save step succeeded. The first run had
no prior cache hit, but the populated cache is available to the next build.

The same run failed at HTTPD link: `fill_eth_status` and
`fill_eth_port_status` were undefined. Its effective kernel `.config` has neither
`CONFIG_RAETH` nor `CONFIG_RAETH_ESW_CONTROL`, so the HTTPD Makefile did not
link `switch_mtk_esw.o`. The next profile update enables RAETH and its ESW control
module. The build log also had `BOARD_HAS_2G_RADIO=0` and
`BOARD_HAS_5G_RADIO=0`; the staged board overrides now expose the integrated
2.4 GHz radio and PCIe 5 GHz radio.

The next automatic push run will verify the corrected radio/switch flags, ccache
reuse, ROMFS contents and diagnostic TRX packaging. Runs #29–#31 produced no
complete ROMFS or TRX. Physical radio operation remains unverified.

## Mi Mini printing recipe gap

The retained vendor 4.4 SDK LPRng ROMFS target installs and strips
/usr/sbin/lpd. It does not install its example printcap in that target.
The stock USB RC path starts lpd after printer detection when enabled;
the inspected startup function does not provision a queue. The Mi Mini
image recipe must demonstrate the installed queue destination,
spool directory and access policy and provide one serialized USB writer
for concurrent LPR/RAW jobs. Build selection and source support alone
do not establish a working queue. The SDK has a vendor-specific LPR receive path: REQ_RECV opens
/dev/usb/lp0 (or /dev/lp0) directly before Receive_job. A printcap change
alone cannot serialize this path with p910nd. The eventual integration
must address direct device ownership and test the actual LPR transaction.
No physical printer test was run.

## Mi Mini SPI layout comparison

On diagnostic revision 0c52f2ee, all five partition offsets and lengths in
the SPI device tree match both pinned Padavan donor tables. Bootloader
and Factory are read-only in the probe. The lower-case firmware label
matches CONFIG_MTD_SPLIT_FIRMWARE_NAME. This is the donor 16 MiB map,
with firmware from 0x050000 to 0xFC0000 and separate Storage.
The factory OS1 ceiling remains 0xC80000 bytes.

CI probe #19 confirms built-in RT2880 SPI and uImage parser symbols.
The SPI and WMAC nodes are disabled. In the retained vendor 4.4 SDK,
palmbus translates spi@b00 to 0x10000b00; the MT7620 clock table
registers 10000b00.spi with the SYS rate. The compatible matches the
RT2880 driver's OF table. The probe node has no reset or pinctrl
properties. The driver invokes device_reset before SPI registration
without checking its return. Clock lookup on a live device, reset
semantics, pin mux, live MTD geometry and rootfs mounting remain
unverified. Do not infer live binding from the linked object alone.

## Classic WebUI controls

Use the shared Classic ON/OFF switch for binary controls on Mi Mini,
including USB/IP acknowledgements when that feature is available.
Preserve keyboard access, explicit confirmation and board capability checks.
Board-wide visual acceptance: NOT RUN.

## R1CM USB/IP diagnostic build

[CI probe #15](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46279697130)
passed on `9df781ca9e75d098ca6711b8700e6656ab54b5ae`. Artifact
15317293701 confirms USB_PRINTER=y, USBIP_CORE=m, USBIP_HOST=m and
VHCI_HCD disabled. The target log links both usbip-core.ko and
usbip-host.ko. The Ethernet topology fixture on this revision also
exited 0 locally.

Image and device acceptance: NOT RUN. The Mi Mini profile leaves USB/IP
disabled and .internal/firmware/boards/boards.json has no image recipe for this board. An isolated
image check must bind both modules and usbipd to the same kernel and
ROMFS, verify the OS1 size limit, then test Windows discovery, printer
driver operation, bidirectional reports and scanner operation separately.
RAW/LPR coverage remains separate.


## Режими роботи R1CM

Один образ Padavan 4.4.198 для Mi Mini має надавати в Classic
«Адміністрування → Режим роботи» перемикач між звичайним роутером
із базовими WAN/LAN, DHCP, NAT та брандмауером і міждіапазонним
Wi-Fi-репітером із вибором мережі та діапазону підключення. Під час
перемикання й перезавантаження зберігати доступ до керування та
налаштування обох режимів. Втрата uplink має дозволяти відновити
підключення або повернутися в режим роутера через локальне керування.

Готовий компонент для штатного OS1 має вміститися в 13 107 200 байтів
із заголовком. Сумісність із конкретним штатним каналом оновлення
перевіряється окремо. Приймання вимагає перевірки фактичного розміру
і ROMFS, запуску обох радіо, двобічного трафіку в режимі репітера,
повторного підключення та переходів між режимами після перезавантаження.
CI поки підтвердив компонування обох драйверів та APCLI. Повний образ
і поведінка на пристрої залишаються неперевіреними.

## Межа штатного OS1

За результатами [аналізу OEM-образів і MTD](MI-MINI-FIRMWARE-IMAGE-ANALYSIS.md)
штатний OS1 займає 0x050000–0xCD0000 і вміщує до 13 107 200 байтів
компонента. OS2 та overlay починаються відразу після нього. Точна межа
приймання цілого HDR1 залежить від каналу оновлення й залишається
непідтвердженою. Breed відсутній за повідомленням власника.

### Router/Repeater integration constraints

Use the existing Classic operating-mode form and preserve the meanings
of sw_mode values 1, 3 and 4. The existing Wi-Fi code has per-band
sta_wisp settings and APCLI startup paths. A manual repeater uplink
must select one band explicitly and prevent the inactive band from
being selected by the legacy 2.4 GHz-first WISP logic. Preserve LAN
management and test downstream DHCP, routing and firewall policy in
both directions before exposing the control in the image.

## R1CM MT7612E PCI alias resolution

[Run 46041332550](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46041332550)
passed on ad69cce6. After depmod, modprobe resolved the synthetic
14c3:7612 PCI modalias to mt76x2_ap in the staging tree. The module
metadata declares no module dependencies. For image acceptance, verify
that the final ROMFS contains the module and dependency/alias indexes
for its kernel release, and that the board startup or hotplug path
actually requests the module. On the device, capture PCI binding,
initialization status and the two radio interfaces before testing
cross-band forwarding. PCIe
enumeration and module loading on the device remain untested.

## R1CM MT7612E module staging

[Run 46039170637](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46039170637)
passed on `fd944cb51ea65e9eb7fd99b289fe4c1d918b19f8`. The staged
module matched the compiled bytes and has vermagic
`4.4.198 mod_unload MIPS32_R2 32BIT`, an empty module dependency
field and the PCI alias for `14c3:7612`. This proves installation into
the diagnostic staging tree and package identity. Boot-time loading,
PCIe binding and final firmware ROMFS remain unverified.

## R1CM dual-radio compile and link

[Run 46038293346](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46038293346)
passed on `1cd9505b31ad73ab1e05b5d5a254212eb904d292`. The effective
config keeps IPv6 and USB printing enabled, APCLI enabled for both
radios and MT76X2_AP=m. The separate mt76x2_ap.ko is ELF32 MIPS REL;
CI linked vmlinux with the integrated radio. Module loading, PCIe
discovery and cross-band forwarding remain NOT RUN.

## R1CM second-radio build gap

The effective kernel config from run 46032959355 enables PCI but leaves
`CONFIG_RT_SECOND_IF_MT7612E` unset. The legacy reference audit records
APCLI on both radios. Before a cross-band test, check the MT7612E Kconfig
dependencies against the MT7620 target, then require both radio and APCLI
selections to survive olddefconfig and both driver paths to link. PCI
enablement alone does not establish PCIe enumeration or dual-radio operation.

## R1CM USB printer driver diagnostic CI

[Run 46032959355](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46032959355)
passed on `e13d32bfb73450f13b7aab53abc042419885d806`. The artifact's
effective config has `CONFIG_USB_PRINTER=y`, and its linked vmlinux
symbol table contains `usblp_probe`. CI also checked that `usblp.o`
was built. USB enumeration, p910nd, LPRD and simultaneous printing
remain NOT RUN.

## R1CM radio diagnostic CI

[Run 46030222319](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46030222319)
passed on `b369e7a27ec726b0a4c061a4ae735e2e1827c41c` in the isolated
Mi Mini branch. Downloaded readelf reports identify both the radio
object and vmlinux as ELF32 MIPS. The vmlinux symbol report contains
mi_mini_probe, mi_mini_remove, mi_mini_radio_attach,
mi_mini_radio_detach, mi_mini_factory_read, mi_mini_factory_write and
RTMPDrvClose. These confirm linkage only. The compile log retains
compiler warnings in gro_cells.h (missing return) and tty_flip.h
(stringop-overflow). Full firmware and hardware acceptance remain pending.

The effective kernel configuration from the same CI artifact enables
`CONFIG_RT2860V2_AP_APCLI=y` and `CONFIG_USB=y`. It leaves
`CONFIG_RT_SECOND_IF_MT7612E` and `CONFIG_USB_PRINTER` unset.
This diagnostic build covers the integrated radio compile path.
Cross-band repeater and USB printer support require a broader board
configuration and separate target evidence.

## Historical owner priority — 2026-11-21; superseded 2026-12-13

At that time the owner deferred Mi Mini until WR1200JS acceptance. The owner
explicitly resumed the Mi Mini goal on 2026-12-13, so this dated deferral no
longer governs the active work. It is retained as history only.

## RBUS stop located; failure propagation still open — 2026-11-07

Resolved the previous partial trace: common/mlme.c MlmeRadioOff uses
include/chip/mac_pci.h:439–440, calling RT28xxPciMlmeRadioOFF. Its explicit RBUS
branch in common/cmm_mac_pci.c:2373–2432 disables DMA and polls DMA/MAC idle.
There is no missing-stop conclusion. The bounded DMA loop can exhaust without
returning failure; MAC timeout logs and continues; the API is VOID. Before
accepting ring release, implement a checked stop/lifetime-retention contract
rather than simply adding a timeout. Exact evidence updated in the close-path
JSON. No source behavior changed; runtime remains unverified.


## RBUS close path remains under review — 2026-11-07

RTMPDrvClose waits indefinitely for DeQueueRunning, then runs MlmeHalt,
RtmpNetTaskExit, APShutdown and RtmpMgmtTaskExit. The later checked PCI radio-off
call is restricted to PCI/PCIE infType, so it cannot establish RBUS DMA idle.
IRQ release precedes ring reset/free, but APShutdown descendants and producer
exclusion still require review. Do not infer a DMA bug from this partial trace,
and do not add a timeout that continues into freeing live memory.
[Exact source/line evidence](evidence/MI-MINI-CLOSE-PATH-2026-11-07.json).
Potential future source step after WR1200JS acceptance: trace APShutdown/MAC
stop specifically for RBUS.
Resolved 2026-12-20: see "RBUS checked stop".


## Background detach ownership trace — 2026-11-07

Pinned nilabsent d2c5846: rbus_main_dev.c detach calls RtmpPhyNetDevExit,
then RtmpRaDevCtrlExit, then RtmpOSNetDevFree. rt_main_dev.c:741–781 removes
APCLI/WDS/MBSS under their feature guards and unregisters the primary netdev.
rt_linux.c:1700–1709 unregisters netdev then releases its netdev_ops;
common/rtmp_init.c RtmpRaDevCtrlExit calls RTMPFreeAdapter. rt_linux.c:1585–1611
frees private netdev metadata and finally free_netdev. The candidate clears
rt2880_dev after that path. Do not add another adapter free after CtrlExit.
This source trace does not yet prove timer/task/IRQ/DMA quiescence: continue
through registered close callback and concrete RTMPFreeAdapter implementation.
No detach code changed; no runtime acceptance claimed.


## MMIO admission implementation — 2026-11-07

Candidate platform probe rejects missing/wrong-sized/wrong-base WMAC resources
before mapping or vendor attach. Host ASan/UBSan tests execute its actual probe
with injected resource/IRQ/map/attach outcomes. Bundle hash and lightweight CI
fixture updated; no target/device acceptance, DTS instantiation or clock/reset
support implied. This was a local host-only candidate step, not board build admission or device
acceptance. With Mi Mini active, the board/image work must review
clock/reset/pinctrl/Factory binding and DT before enabling a bootable board DT.


## Background DT resource review — 2026-11-07

Exact OpenWrt reference606ee33b8a049244759de735a48e98b00ec8ad5c identifies
WMAC MMIO0x10180000/0x40000 and CPU interrupt6; EEPROM cells at Factory0/0x8000.
These are source references, not device evidence or a ready vendor4.4 DTS.
Current adapter acquires mapped MMIO+IRQ but no clock/reset/pinctrl ownership;
Factory binding expects case-sensitive `Factory` whereas reference DTS uses
`factory`. Reference modern clock/NVMEM bindings are not pinned4.4 bindings.
Reference firmware0x50000/0xf80000 preserves tail partitions and must not be
adopted as the owner's Padavan partition map. CPU IRQ6 must be resolved through
DT irq domain, not assumed to be global Linux IRQ6. Next: resolve these adapter
and binding contracts before creating/enabling a bootable board DT.
[Exact source/blob evidence](evidence/MI-MINI-DT-RESOURCE-REFERENCE-2026-11-07.json).


## Background source check — 2026-11-07

Fresh nilabsent master c29b12da69b1593a6e8cf65cd43767fc99bb6386 has the same
RT2860 radio subtree SHA ee88f6d0b37bab21bbc2ec34eb7c49480e297818 as pinned
d2c5846299949c57a4e867284069900b561dd2a4. A radio donor rebase is not needed
merely because master advanced; other board/package files can still differ.
The platform adapter requires `xiaomi,mi-mini-mt7620-radio`, but pinned kernel
DTS has no such node and the installer explicitly leaves DTS unchanged.
A linked probe/attach symbol is therefore insufficient to instantiate the
radio. Next board step: review DT resources, IRQ/reset/clock/Factory binding
and image integration; do not invent numeric resources from another board.
[Exact evidence](evidence/MI-MINI-RADIO-DONOR-AND-DT-2026-11-07.json).


## Historical scope and schedule — owner clarification 2026-11-07

This section preserves the 2026-11-07 [audit and plan](MI-MINI-AUDIT-2026-11-07.md),
not just enabling LPRD. The spare-interval schedule was superseded on 2026-11-17;
the later WR1200JS deferral was superseded when the owner resumed Mi Mini on
2026-12-13. The completed audit is a source inventory and plan, not board
acceptance. LPRD's profile change remains a separate recorded change.

| Phase | Current state / next action |
| --- | --- |
| Hardware/source audit | Report complete; verify exact R1CM revision, bootloader, MTD and current donor sources before dependent work |
| Board and image port | Existing isolated radio/kernel candidate only; complete Ethernet, DTS/platform, GPIO, USB, both radios and safe image layout |
| Router and repeater networking | Not accepted; prove routed mode, both repeater directions, DHCP, WAN/LAN mapping, all Ethernet jacks and management recovery |
| Manual repeater/WISP | In the image; WAN uses only the selected band's WISP profile. Device acceptance NOT RUN |
| Automatic dual-band uplink | In the image (`auto5`/`auto2`, `mimini-uplink`); host policy and pinned-RC checks pass. Device acceptance NOT RUN |
| USB/Ethernet printing | p910nd and LPRD in the image, LPR answers a busy printer with ACK_RETRY, LAN-only ports, network printer inventory on the printer page. Actual printers NOT RUN |
| WebUI and safe mode changes | Extend existing authenticated pages in the approved style; preserve Router mode, configuration and management access with rollback |
| Release/device acceptance | Open; target modules, full image/ROMFS/size/SHA256 and separately authorized runtime tests remain required |

That was the proposed next action under the superseded WR1200JS deferral. With
Mi Mini active, continue from the existing board/radio candidate, close the
board and image gaps, and keep `.internal/firmware/boards/boards.json` disabled until image gates pass.
Use the same checkout and branch, preserving unrelated workspace changes.

## Printing and execution priority — 2026-11-07

Owner-approved candidate profile change: include LPRD in addition to the
existing USB RAW/p910nd route; leave U2EC excluded. See
[the current dependency decision](MI-MINI-DEPENDENCY-REVIEW.md).
No image/target/device or printing acceptance is established by this selector.
Keep `.internal/firmware/boards/boards.json` disabled until the complete Mi Mini board/image gates pass.
The earlier WR1200JS deferral is superseded by the owner's 2026-12-13 resumption.
Reuse existing printer controls, enforce LAN access, preserve Router mode, and
implement manual WISP before automatic stability-based uplink selection.

Status 2026-12-19: `.internal/firmware/boards/boards.json` admits Mi Mini (see "Board admission on main").
Printer ports are LAN-only. Manual and automatic Wi-Fi uplink are implemented.

## Windows USB printer and MFP support

- Reuse the existing USB RAW/p910nd and LPR print server. Evaluate a Windows
  helper that discovers the router and attached printer on the LAN, shows the
  printer model, and configures the existing RAW/LPR connection with the
  manufacturer's Windows driver. Verify discovery and printing after router
  restart and USB unplug/replug.
- Investigate optional USB/IP separately for native Windows Plug and Play,
  scanning, and bidirectional printer status. Verify client compatibility
  with the vendor 4.4.198 kernel, first attach, reconnect, printing, scanning,
  and consumables/status reporting on a named MFP and Windows version.
  Define ownership when two clients request the device and verify that RAW/LPR
  can regain access after USB/IP detaches.
- ASUS EZ Printer Sharing is a reference for the Windows workflow and
  scanning on compatible devices. Its historical U2EC/vuhub path is distinct
  from the USB/IP candidate. U2EC stays excluded from the Mi Mini profile.
  See the [ASUS setup guide](https://zentalk.asus.com/t5/faq/wireless-router-how-can-i-use-ez-printer-sharing-with-asus/ta-p/407280)
  and [compatibility list](https://www.asus.com/event/network/printer_server/).
- The [Mi Mini diagnostic run](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46279697130)
  linked both USB/IP host modules at `9df781ca`. Full image packaging,
  Windows interoperability, and physical acceptance remain open.
  Mi Mini work is active under the owner's resumed goal.

The Mi Mini image preparation step must apply
`python3 .internal/firmware/overlay/padavan-4.4/candidates/mi-mini/add-printer-web-help.py <sdk-root>`
before packaging Classic WebUI. The help includes the official ASUS download
page and states the interoperability limit. The overlay was checked on a
copy of the Classic ASP page. Mi Mini image and router checks remain open.

## Supplied MI-MINI config — 2026-10-03

## Isolated radio CI record — 2026-10-26

Two diagnostic Mi Mini radio/kernel candidate runs succeeded; the later run
linked an isolated MIPS `vmlinux`. Neither built firmware nor tested the router.
Both diagnostic artifacts are no longer available through GitHub's artifact
API. Run IDs, exact commits and verification limits are preserved in
[the CI evidence record](evidence/MI-MINI-RADIO-PROBE-CI-2026-10-26.md).

## Additional local references — 2026-10-18

User-found stock images, bootloader and Factory-like dumps have been preserved
outside Git with verified SHA256 copies. See
[analysis and usage limits](MI-MINI-USER-FILES-2026-10-18.md).
The supplied board.h matches the pinned board; the EEPROM patch is not approved
for incorporation. This reference import does not establish runtime acceptance.

## Original supplied profile

Preserved unchanged as mi-mini.source.config, SHA256
2b20dd63a39ebe46eb402b71cf018c91eb63aeff13cc5045f1a928f55516c9e3.

File selects XIAOMI / MT7620 / MI-MINI. Matches pinned nilabsent board
trunk/configs/boards/XIAOMI/MI-MINI, d2c5846299949c57a4e867284069900b561dd2a4.
This establishes the supplied profile's target, not the remote router identity.
Board sources report 128 MiB RAM, one USB port, no gigabit LAN/WAN, integrated
2.4GHz radio and MT7612E second radio. EEPROM offsets and 3.4 driver selectors
must be translated against actual 4.4 drivers and MTD layout, not copied blindly.

QUIC=y while OPENSSL_35 is commented despite the file's documented prerequisite.
Resolve in the derived profile against actual build recipes. ZRAM=y is a module
inclusion request, not evidence the service is enabled at runtime.

Large enabled functions include Samba, miniDLNA, Transmission and its web UI.
The approved storage/media exclusions are applied below. Camera and printer
services remain selected; no additional removal was authorized in this step. Determine
the actual remote-access tunnel requirements before omitting VPN support:
both WireGuard and AmneziaWG selectors in this supplied file are commented.

User approved excluding Samba, miniDLNA, Transmission and Aria from the second
router profile. Derived mi-mini.config now comments SMBD, WINS, SMBD_SYSLOG,
TESTPARM, MINIDLNA, TRANSMISSION, TRANSMISSION_WEB_CONTROL, ARIA and
ARIA_WEB_CONTROL. Original supplied profile remains the reference copy.
Other packages have not been implicitly excluded by this instruction.

Current WR1200JS 4.4 workflow remains unchanged; no MI-MINI image compiled.

Pinned vipshmily4.4 board directory inspected on2026-10-03: no MI-MINI board
profile. DTS directory contains mt7620a.dtsi and mt7620a_eval.dts but no
mi-mini.dts. config.arch has non-MT7621 tuning fallback24kec. These are useful
porting components, not a complete board port. Need actual MT7620 SoC/ethernet/
radio support, board DTS and kernel template before admitting MI-MINI to CI.

## Driver and DTS audit, 2026-10-03

Located vendor Ethernet at drivers/net/ethernet/raeth. raether.c OF match table
names mt7623-eth, mt7622-raeth and mt7621-eth, with no MT7620 match. The switch
ioctl_mt762x.c retains MT7620-specific branches, including CONFIG_RALINK_MT7620.
Platform Kconfig exposes SOC_MT7620 instead; leftover switch branches do not
prove they are selected or correctly integrated. Must inspect/register the
actual MT7620 Ethernet path rather than treating switch comments as support.

prepare-mi-mini-profile.py now creates the reduced profile from the untouched
source, validates target identity and rejects duplicate/missing selectors.
Executed on supplied source: precisely four active lines changed (SMBD,
MINIDLNA, TRANSMISSION, TRANSMISSION_WEB_CONTROL); Aria and other related flags
were already commented and remain so. All other original lines preserved.

Pinned 4.4 arch/mips/ralink/Kconfig exposes SOC_MT7620, but this does not
provide the board peripherals. mt7620a_eval.dts describes only an evaluation
board, 32MiB memory and UART bootargs. mt7620a.dtsi contains CPU/sysc/intc/memc/
UART nodes; no Ethernet, SPI flash, PCIe or USB nodes are defined there.
It cannot serve as a complete Mi Mini device description unchanged.

The MediaTek vendor wireless Kconfig offers first-radio MT7602E/MT7603E/
MT7615E/MT7622/MT7626/MT7915 and second-radio MT7612E. It has no first-radio
MT7620/RT2860 selector matching the nilabsent MI-MINI integrated 2.4GHz radio.
MT7602E is not a valid substitute merely because names are similar. Need an
actual MT7620 integrated radio driver port or a supported alternative with
Padavan control-plane integration. MT7612E second-radio support is present.

Next source search: locate Ethernet implementation under actual vendor path,
then inspect potential MT7620 Linux4.4 donors for integrated radio and platform
support. Do not publish a nominal dual-image workflow that silently loses2.4GHz.

## Mi Mini SDK board profile in CI #28

[CI #28](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/49136818644)
passed at `aca4e3a5b728770eaa02a60a2ae1718ef5948e84`. The stage step
installed `board.h`, `board.mk`, the Padavan partition table and the
resolved kernel configuration under `trunk/configs/boards/MI-MINI`.
The step compared the staged configuration byte-for-byte with the
configuration of the linked diagnostic kernel. Firmware ROMFS, TRX
packaging and physical boot remain unverified.

## Mi Mini Ethernet blocker in CI #32

[CI #32](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/49150147957)
at `5a07a25ef735e490376df8630f4e8422fe8f91c3` restored the compiler
cache saved by #31. It stopped before ROMFS in `debug_proc_init()`:
`ra_dbg_proc.c:1770` references undefined `PROCREG_DIR`. The current
RAETH header defines that directory for MT7621, MT7622, MT7623 and
Leopard. The driver also lacks an MT7620 OF match, so adding a directory
name alone would leave the board without a matching Ethernet driver.

A candidate for the kernel side is the
[LEDE 4.4 MT7620 Ethernet and switch path](https://lwn.net/Articles/677626/).
Before selecting it, trace the required DTS resources and replace or adapt
the Padavan ESW ioctl consumers in RC and HTTPD. Validate WAN/LAN isolation
and the all-LAN repeater mapping on R1CM separately from kernel linking.

## Padavan 3.4 alternative Ethernet donor

The [Padavan 3.4 RAETH Makefile](https://github.com/nilabsent/padavan-ng/blob/master/trunk/linux-3.4.x/drivers/net/raeth/Makefile)
selects `ra_esw_mt7620.o` and `mtk_esw/ioctl_mt762x.o` for MT7620 with
ESW control. The MT7620 source provides indexed VLAN programming, PVID
programming and MAC-table handling. Its WAN port defaults to the compile-time
board setting. Preserve the existing Padavan ioctl vocabulary where possible,
but check each required operation against the actual 4.4 handler. In particular,
the sampled 4.4 driver does not implement `MTK_ESW_IOCTL_WAN_PORT_X_SET`,
which RC uses to request a WAN port change. A successful driver bind alone
cannot satisfy selectable WAN. The legacy Padavan implementation is a
reference for the control plane; the kernel driver still needs 4.4 integration.

## MT7620 swconfig integration requirements

In the pinned LEDE source, `soc_mt7620.c` registers the internal switch via
`mt7530_probe(..., gsw->base, NULL, 1)`. The driver supplies `enable_vlan`,
VLAN member and tagged-port configuration, PVID, apply, and link readback.
Padavan must stage both VLAN slots and each physical port's PVID before
apply. The driver interprets the PVID setter argument as a VLAN slot
when applying it, then writes that slot's configured VID. Use slots 1
and 2 with matching VIDs for the initial LAN/WAN layout. Clear the WAN
slot when switching to all-LAN mode.

The donor VTCR helper logs timeouts but does not propagate them. The
apply operation therefore cannot by itself prove isolation. Propagate
the timeout and verify VLAN membership, CPU tags and per-port PVID
readback before exposing a working WAN/LAN selector. An apply failure
can occur after partial hardware writes. Exercise recovery and check
actual forwarding on every jack in both modes during physical acceptance.

## Ethernet and manual uplink integration

Revision `f3583d9a980212fccf2627813b36911d55b3edd4` packages MIPS
`swconfig` with `libnl-tiny`, and Classic saves the uplink source, Wi-Fi
band and WAN socket using the existing WAN form. An explicit Ethernet
selection takes precedence over a previously configured WISP profile.
On startup, RC uses the saved WAN socket in router mode. In wired AP
mode or with a valid manual WISP profile, it selects all-LAN Ethernet
with a tagged VLAN 1 on the CPU link. A USB printer or wired client can
remain on LAN across these modes.

The switch transaction validates the previous map, applies the requested
map and reads back VLAN membership, tags and PVIDs. A failed apply or
readback triggers a verified attempt to restore the previous map. Host
simulation covered successful transitions, failed apply, failed rollback,
and router → repeater → router for WAN, LAN1 and LAN2, with a factory
switch map restored at simulated reboot. The browser-side selector was
also exercised in a JavaScript harness.

[CI #52](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50369758202)
builds that revision and checks the packed WAN page, HTTPD fields and RC
script reference. Its image result was pending when this record was made.
Physical acceptance still needs traffic and management checks on all
three sockets, DHCP and forwarding in both Wi-Fi uplink directions, and
reboot and return to Ethernet. Automatic wireless band selection remains
open.

## Diagnostic image #57

[CI #57](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50484401323)
built revision `2078d7a61044cfe755ef928ae7a552f530317c31`. Independent
inspection of artifact `17308342116` passed the uImage CRC, both R1CM
size limits and the ROMFS listing. The TRX is 7,008,200 bytes. Its
SHA-256 is `9a26dd58e333bc556a0b37ebcc81fb66bfa207f9d7b266cbb9f764b7ddc7c72c`.

The packed `mimini-boot-status` reports Wi-Fi association, the IPv4
default route, and switch VLAN/PVID readback. The firmware remains a
diagnostic candidate pending physical acceptance. The separate
[WNM compile probe #58](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50485069834)
uses the same source revision with the WNM option enabled.

## Band Steering driver ABI

A MIPS cross-compile of the `BNDSTRG_MSG` declarations gives these byte
sizes and field offsets for the current donor headers.

| Radio | Size | Alignment | Action | OnOff | Band | FrameType | Time | Addr |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MT7620A 2.4 GHz | 24 | 4 | 0 | 1 | 2 | 9 | 12 | 16 |
| MT7612E 5 GHz | 32 | 4 | 0 | 3 | 4 | 12 | 16 | 24 |

Use a separate wire representation for each radio and validate incoming
message lengths before decoding. The ABI result is compile-time evidence.
Driver handler validation, daemon integration and a two-radio runtime
test remain open.

### Band Steering policy for the Mi Mini image (2026-12-19, superseded 2026-12-20)

On 2026-12-19 Band Steering was excluded from the image, because support on
the 2.4 GHz MT7620A was not established (`exclude-band-steering.py`). The
section "Band Steering on both radios (2026-12-20)" below replaces that.

## 802.11v build-path evidence

The pinned MT7612E vendor build selects `common/wnm.o` and
`common/wnm_tlv.o` when `HAS_DOT11V_WNM_SUPPORT=y`. Its vendor
`config.mk` defaults that switch to `n` and adds
`DOT11V_WNM_SUPPORT` when enabled. The Mi Mini kernel builds through
`mt76x2_ap/Makefile`, which currently omits those objects and that flag.
The vendor source has a BSS Transition Management query and response
path. An opt-in build must exercise the matching objects and flag before
checking BTM frames on the physical 5 GHz radio. The MT7620A 2.4 GHz
equivalent remains unverified.

### Shared MT7612E work with WR1200JS

Both boards use the pinned MediaTek MT7612E kernel build. The manual
`probe_5g_wnm` input uses `tools/mt7612e-wnm.sh` to select the two vendor
objects and `DOT11V_WNM_SUPPORT`, then requires defined WNM initialization,
profile and action symbols in the linked module. For WR1200JS this is a
reports-only build; the Mi Mini probe stops at the kernel and modules.

The exact SDK archive contains declarations and calls for
`WNM_ReadParametersFromFile` and `WNM_Action`, with no C definitions in
the MT76x2 driver. `PeerWNMAction` exists but belongs to a separate vendor
dispatch path. Close this gap before enabling the feature by default:
wire one per-BSS default-off profile, route the WNM action through the
correct driver path, verify the linked and packaged module for each board,
then capture BTM frames and test main and guest association on both radios.
The two boards require independent physical verification.

Mi Mini [CI #56](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50482226968)
on `8111df4aea` fails before module linking. The first MT7612E WNM
errors are an unknown `PRTMP_ADAPTER` type in `dot11v_wnm.h` and missing
WNM element types in `wnm.h`. [CI #55](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50482015428)
on the same revision passed the default TRX build. The local shared
helper adds link checks, while the header dependencies and missing
definitions remain open.

The action table uses `WNM_CATEGORY_BSS_TRANSITION` (18) as an internal
dispatch value. The SDK also defines the on-air `CATEGORY_WNM` as 10.
The existing query and response handlers read variable fields from the
received frame. Before connecting them to the action table, validate
the fixed fields and the remaining length before each variable read
and copy. The local preparation retires only the unused declarations
and the DMS-only object with missing SDK types.

The updated probe registers the real on-air WNM category, admits only
BTM query/response frames for an enabled BSS, and reads the opt-in
`BssTransitionEnable` profile per BSS (later changed to `WNMEnable`, see below). Preparation was checked against
the pinned SDK. Target compilation and physical tests remain pending.

[CI #58](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50485069834)
reached the action table and failed because the SDK defined `CATEGORY_WNM`
only with PMF enabled. Commit `33d4c013e7` made the category independent
of PMF. [CI #59](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50485316991)
passed that point and failed in the transmit path, which called the missing
`DMSPktInfoQuery` with an undefined `apidx`. Commit `4249545ff1` removes
that DMS hook from the opt-in BTM build. [CI #60](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50485605511)
checks that revision with the WNM option enabled.

CI #60 reached `wnm.c` and failed because the vendor keeps the per-BSS
`WNMCtrl` field and the BTM state machine under `CONFIG_DOT11V_WNM`.
Commit `a801768858` enables that flag in the opt-in build.
[CI #61](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50487784743)
then failed on early `MAC_TABLE_ENTRY` references in DMS/TFS declarations.
Commit `50a915242b` removes those declarations and the call to the missing
DMS station cleanup from the BTM-only build.
[CI #63](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50490109960)
is testing that commit.

The default diagnostic [TRX #62](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50487852860/artifacts/17309552537)
at `ab1f79b27c` passed independent CRC, ROMFS and both R1CM layout size
checks. It is 7,008,156 bytes and has SHA-256
`237b5a6ea16d8dd2b3084bdfe14af6441ba4706648ae6b06522af1fee15c2d09`.
The opt-in WNM path is evaluated separately from this image.

### 802.11k/v/r per radio (2026-12-19)

**2.4 GHz, MT7620A, rt2860v2 from padavan-ng `rtsoc/2.7.X.X`.** The driver
has no RRM, WNM or FT implementation: no `rrm.c`, `wnm.c`, `ft.c` or
`ap_ftkd.c`, only the `dot11r_ft.h` header, and its Makefile selects none of
them. 802.11k/v/r are not available on this radio.

`hide-unsupported-2g-roaming.py` removes the `rt_HT_80211KV` and
`rt_HT_80211R` rows from the Classic 2.4 GHz page and drops them from the
HTTP variables. Its `--verify-image` mode checks the ROMFS page. The factory
defaults (0) stay.

**5 GHz, MT7612E.**
- `tools/mt7612e-wnm.sh` now reads `WNMEnable`, the per-BSS key RC writes
  from `wl_HT_80211KV`. This is the same as on `main` for WR1200JS, PR #25.
  Nothing writes `BssTransitionEnable`, so the earlier key could never enable
  BTM.
- The pinned RC wrote a `WNMEnable=0` default before the real record and
  duplicated the k/v/r block, and the driver reads the first match. The ROMFS
  build now runs `tools/prepare-wifi-kvr-config.py`, which leaves one record
  per key and fixes the `FtSupport` format. The image check requires exactly
  one `WNMEnable` record.
- `probe_5g_wnm` together with `probe_romfs` now builds the TRX with the WNM
  module and verifies the shipped `mt76x2_ap.ko`.

CI #66 compiled the 5 GHz RRM and FT objects (`rrm.o`, `ft.o`,
`ap_ftkd.o`), and CI #64 compiled WNM. Classic shows `wl_HT_80211KV` and
`wl_HT_80211R`, both factory 0. The Mi Mini image, built on a push or with
`probe_romfs`, therefore always enables `RT_DOT11K_RRM`, `RT_DOT11R_FT` and
the WNM preparation.

The image check requires:
- both kernel options;
- the WNM handlers;
- `RRM_ReadParametersFromFile`, `RRM_PeerNeighborReqAction`,
  `FT_rtmp_read_parameters_from_file`, `FT_AuthReqHandler` and
  `FT_AssocReqHandler` in the shipped `mt76x2_ap.ko`.

Management frames, client behavior and FT key distribution remain unverified.

## Board admission on main (2026-12-19)

`.internal/firmware/boards/boards.json` admits `mi-mini` with recipe `mi-mini`. `tools/repository/board_catalog.py` checks:
- MT7620 and `linux-4.4.x`;
- the required board, radio and image-gate files;
- the Padavan Firmware limit 0xF70000 in `check-os1-image.py`;
- that `mi-mini-radio-probe.yml` runs the KVR record fix, the 2.4 GHz roaming hide, the Band Steering exclusion and the padavan-firmware ROMFS check.

`build-multiple-boards.yml` selects only the `wr1200js` recipe. A request there for `mi-mini` is refused with the name of the workflow that builds it.

`mi-mini-radio-probe.yml` builds on pushes to `main`, to `codex/mimini-radio-audit` and to `feat/mimini-*` branches, so a change is built before its PR is merged. Only `main` can publish a release.

`tools/package-mi-mini-release.py` produces the `mi-mini-release` artifact. It checks the TRX against its CI checksum, the R1CM Padavan Firmware limit and the `MI-MINI` header. It writes the ZIP with fixed timestamps, the release notes marked "not tested on a physical router", and `release.json`.

A manual run with `probe_romfs` and `publish_release` on `main` publishes the pre-release `mi-mini-r1cm-build<N>`. It never replaces an existing tag.

Device acceptance is still open, so the status stays `device-runtime-unverified`.

## Automatic Wi-Fi uplink (2026-12-19)

The WAN page offers four Wi-Fi uplink bands: 2.4 GHz, 5 GHz, automatic with 5 GHz preferred (`auto5`) and automatic with 2.4 GHz preferred (`auto2`). Automatic mode needs a WISP profile on both bands.

**RC (`prepare-mimini-apcli-policy.py`).**
- In repeater mode `get_apcli_wisp_ifname()` returns only an APCLI the Mi Mini policy selects.
- Manual mode now always uses the selected band. Stock code returned the stopped 2.4 GHz APCLI when both WISP profiles were set and 5 GHz was selected.
- Automatic mode keeps both APCLIs associated. WAN uses `mimini_uplink_active`, else the preferred band, else the other configured band.
- At boot RC starts `/usr/bin/mimini-uplink run <preferred> <active>`.

**Daemon (`mimini-uplink.c`, policy in `mimini-uplink-policy.h`).** Every 5 s it reads:
- association on `apcli0` (2.4 GHz) and `apclii0` (5 GHz) with `SIOCGIWAP`;
- signal with `SIOCGIWSTATS`, treated as unknown when the driver gives no dBm value;
- an ICMP echo to the default gateway of the active APCLI, up to two attempts, bound to that interface.

| Rule | Value |
|---|---|
| Failover | 3 failed checks (no association or no gateway reply), standby associated and at least -85 dBm |
| Return to preferred band | 12 good checks at least -72 dBm and 300 s on the current band |
| Verification of a new uplink | gateway reply within 60 s, otherwise revert without verification |
| Hold after a failed verification | 60 s, doubling to 960 s; reset by a verified switch |

A switch sets `mimini_uplink_active` and asks RC for `restart_whole_wan` (stock `full_restart_wan()`). `mimini-uplink status` and `mimini-boot-status` show the state from `/tmp/mimini-uplink.status`.

**Checks.**
- `check-mimini-uplink.c`: policy sequences, route lookup, the switch request, ICMP on loopback and status output.
- `check-mimini-apcli-policy.py`: compiles the patched pinned `net_wifi.c` selection with NVRAM stubs over router, Ethernet, manual and automatic cases.
- The TRX gate requires `usr/bin/mimini-uplink`, the four WAN options, their translations and the RC markers.

`mimini-boot-status` now uses `type`; BusyBox ash in the image has no `command` builtin. CI rejects `command -v` in the Mi Mini router scripts.

Not verified on a device: signal readout on both drivers, switching time, DHCP renewal after a switch and client behavior during it.

## VPN stack from WR1200JS (2026-12-19)

The Mi Mini image carries the same VPN stack as WR1200JS. Pre-release build 68 had none: `CONFIG_FIRMWARE_INCLUDE_AMNEZIAWG=y` did nothing without the AmneziaWG port, and its release notes were corrected.

**Contents.**
- WireGuard (built into the kernel) and AmneziaWG (module), client and server, with the AmneziaWG obfuscation fields.
- The separate wg2 server.
- Stored client profiles (`wr-vpn-profile`) with export to a file or a QR code.
- VPN interface and handshake status on the Classic VPN pages.
- PPTP and standalone L2TP removed, as on WR1200JS. PPP/PPPoE stays.

**Build.**
- The compile step installs `net/amneziawg` from the pinned nilabsent tree (`add-amneziawg.py --no-template`). `configure-mi-mini-radio-probe.sh` enables `CONFIG_WIREGUARD=y` and `CONFIG_AMNEZIAWG=m`.
- The ROMFS step runs the WR1200JS VPN scripts in the WR1200JS order, then `enable-vpn-stack.py`. That script moves the scripts' `BOARD_WR1200JS` conditions to `BOARD_MIMINI` and the wg2 install rule to `MI-MINI`, and refuses a tree with any `BOARD_WR1200JS` left.
- Mi Mini has no connected-devices radio sampler. The 5 s `httpd` loop that drives the handshake sampler gets empty device callbacks.

**Checks.**
- `enable-vpn-stack.py --verify-image`: kernel and firmware selectors, `amneziawg.ko`, `awg` and `wg-standard` as distinct MIPS binaries, `wgc.sh`, `wgs.sh`, `wg2-server.sh`, page, `httpd` and `rc` markers, translations, legacy PPTP/L2TP absent.
- The shared WR1200JS checkers run under QEMU with the image BusyBox: WireGuard server export, wg2 lifecycle, profile service lock, profile tools and the profile manager. Also run: VPN status UI and storage permissions image checks.
- Locally all source edits were applied in the ROMFS step order to the pinned SDK without conflicts.

Not verified on a device: tunnels, the wg2 server, firewall rules and handshake sampling.

## Network printer inventory (2026-12-19)

The USB printer model was already shown by stock Classic on the network map (`device-map/printer.asp`). For printers attached directly to the LAN, the printer page now lists hosts that accept print jobs.

- `mimini-printer-scan` reads complete ARP entries on `br0` and connects in parallel to TCP 9100 (RAW), 515 (LPR) and 631 (IPP), 800 ms in total. It sends nothing to other networks and only opens and closes TCP connections.
- `add-network-printer-inventory.py` adds `<% mimini_lan_printers(); %>` to httpd and a table to the printer page.
  - The handler reads `/tmp/mimini-lan-printers` and accepts only address, MAC and port characters.
  - When the cache is missing or older than 60 s, the handler starts a background refresh. A request never waits for a scan, and the scanner refuses a run while one is in progress or the cache is under 30 s old.
- `mimini-boot-status` prints a fresh scan.
- **Checks:**
  - `check-mimini-printer-scan.c`: ARP filtering, probes against local listeners, cache freshness and a missing ARP table;
  - the handler compiled with stubs rejected injected and malformed lines;
  - the image gate checks the page, httpd markers, the scanner ELF and translations.

The list contains only hosts in the router's ARP table. A printer that has not communicated recently appears after it does.

## USB/IP stack from WR1200JS (2026-12-20)

Earlier the image had the USB/IP modules and `usbip`/`usbipd` only on push builds. A manual `probe_romfs` build (the `publish_release` path) had no USB/IP unless `probe_usbip_host` was also set. There was no service or Classic control.

- `MIMINI_USBIP` is now true for every image build.
- `CONFIG_FIRMWARE_INCLUDE_USBIP=y` in `mi-mini.config`.
- The ROMFS step uses the WR1200JS stack:
  - the shared `user/usbip` Makefile, which links statically without a build-host RPATH;
  - the alignment-safe `usbip_network.{c,h}` and length-checked `usbip_common.c` from the overlay;
  - `add-usbip.py --no-template` and the `tools/usbip/prepare-*` chain: status, firewall, default-off lifecycle, Classic controls, inventory, HTTP actions, export settings;
  - the `wr-usbip` service and its policy scripts.

  This replaces the Mi Mini makefile and its own wire-field patch.
- Host side only: the kernel keeps `usbip-core` and `usbip-host`; VHCI is not built.

**Image checks:** the modules and `modules.dep`, MIPS `usbip`, `usbipd` and `export-table`, the printer page, httpd markers, translations and shipped scripts. Also: `usbip`/`usbipd` version under QEMU, `check-restore.py` with the image BusyBox, `verify-settings-image.py` and `verify-usbip-elf.py`.

Not verified on a device: attaching a printer or MFP from Windows, scanning, status and return to RAW/LPR after detach.

## RBUS checked stop (2026-12-20)

This resolves the open item from the 2026-11-07 close-path review.

**Source path** (nilabsent `d2c58462`, rt2860v2). `RTMPDrvClose` stops DMA through `APShutdown` → `MlmeRadioOff` → the RBUS branch of `RT28xxPciMlmeRadioOFF` (`common/cmm_mac_pci.c`). That branch clears `EnableTxDMA`/`EnableRxDMA` and waits up to 1 s for `TxDMABusy`/`RxDMABusy`, but it continues without reporting a timeout. `RTMPDrvClose` then releases the IRQ and calls `RTMPResetTxRxRingMemory`: with `RESOURCE_PRE_ALLOC`, that frees the packets attached to the rings. At detach `RtmpRaDevCtrlExit` frees the ring memory. If DMA were still busy, the hardware could write into freed memory.

**`prepare-rbus-checked-stop.py`,** applied to the reconstructed candidate before installation:
- The RBUS branch records the outcome in `mi_mini_rbus_dma_idle`. `RTMPDrvClose` clears it at start, so an earlier radio-off cannot vouch for this close.
- Before the ring reset, when idle is not confirmed, `RTMPDrvClose` disables DMA again and polls up to 100 ms.
- If DMA is still busy, the rings are kept: no reset at close and no free at detach. The driver logs the error and sets `mi_mini_rbus_rings_retained`, and `rt28xx_init` refuses to open the radio again until reboot.

A timeout never leads to freeing memory that DMA may use; the cost is a leak until reboot. The DMA wait and the dequeue wait themselves are unchanged.

**Checks.**
- Applied locally to the pinned candidate after `radio-source.diff`; a second run is refused.
- CI compiles the driver and requires both symbols in `vmlinux`.

Whether the stop ever times out on real hardware is not observed.

## Band Steering on both radios (2026-12-20)

**Owner rule:** a board gets Band Steering only when every radio supports it.
Owner decision of 2026-12-19 (AGENTS.md §9): for a board whose release is
marked untested on a router, support is proven at source, compile and image
level; physical acceptance is a separate step.

**Driver, 2.4 GHz.** rt2860v2 carried an older steering generation: a 24-byte
message without ReturnCode/TableIndex and a different ACTION_CODE numbering.
`transplant-band-steering.py` copies the MT7612E files `ap_band_steering.c`,
`band_steering.h` and `band_steering_def.h` from the prepared mt76x2 tree, so
both radios speak one protocol and `band_steering_def.h` is the same file in
both drivers. Names of the newer driver base are mapped:
- `WMODE_CAP_5G` → `PHY_MODE_IS_5G_BAND`;
- `MBSSID[0].wdev.bssid` → `MBSSID[0].Bssid`;
- main-BSS admission by `pEntry->apidx` and the `MULTISSID_STRUCT` of the BSS.
`ap_auth.c` passes its BSS. `ap_sync.c` passes NULL, as mt76x2 does, so on
both radios authentication is steered and probe requests are not.

**Driver extensions.** The WR1200JS preparers (grant query 0x72/0x73, OFF
acknowledgement, uninitialized OFF, main BSS only) run on the pinned mt76x2
before the transplant, so the 2.4 GHz radio gets exactly the 5 GHz code. The
transplant refuses an unprepared donor.

**Service.** `tools/band-steering/prepare-source-integration.py` accepts
`MI-MINI`: the same drivers, NVRAM, rc, web and package steps as WR1200JS.
`prepare-board-defaults.py --board MI-MINI` writes only the factory-OFF
default; the Mi Mini configure script selects `CONFIG_RT_BAND_STEERING`.
The daemon is built with `WR_BAND_2G_PROTOCOL=WR_MT76X2`. Its coordinator,
session, grants and policy were already per radio; heartbeat is mt76x3-only
and the 5 GHz legacy kick stays 5 GHz-only. `check-mt76x2-pair.c` drives the
coordinator with two MT76X2 radios: handshake by band, 2.4 GHz hold, 5 GHz
preference and fallback, kick cooldown, 2.4 GHz re-grant, acknowledged stop.

**RC.** Four Band Steering preparers change `net_wifi.c`, so the manual WISP
policy (`prepare-mimini-apcli-policy.py`) is applied to the prepared file in
the ROMFS step, not to a copy of the pinned one.

**Image checks.** `verify-band-steering-image.py`: kernel selector, both
driver objects and the shared layout, entry points in vmlinux and
`mt76x2_ap.ko`, the daemon reporting `WR_MT76X2` for 2.4 GHz under QEMU, RC
lifecycle strings, factory OFF default and the Classic control. Also the
WR1200JS `verify-package-closure.py` and `verify-status-image.py`.

Not proven: steering on a router, client behaviour, the 0x72 grant query on
the MT7620A at run time.

## CI packaging progress and failure monitor

- [#33](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/49158215074)
  linked the kernel with the LEDE Ethernet sources and stopped in dosfstools
  because the runner lacked the AM_ICONV macro from gettext.
- [#34](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/49159170650)
  passed dosfstools and stopped because the ntfs-3g archive lacked a generated
  configure script.
- [#35](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/49159807486)
  built ntfs-3g, then stopped because the SDK lacked vendors/XIAOMI. Its
  diagnostic upload contained build logs; TRX packaging did not finish.
- [Agent build failure monitor](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/49160356754)
  ran automatically after #35 and explicitly reported run 49159807486.
  The job completed successfully and uploaded its failure report.
- [#36](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/49160518528)
  checks the Xiaomi packaging path at 12e0e2c1. Runtime acceptance remains
  separate from this diagnostic build.

## RAW and LPR contention on the R1CM USB printer

The Linux 4.4 usblp open path serializes ownership under usblp_mutex and
returns EBUSY while the same interface is open. RAW p910nd retries device
open with increasing delays. The vendor LPR request handler opened the
device before Receive_job and returned on open failure without a response.

Since `8ae26411` the image patches that handler: on EBUSY it sends
ACK_RETRY, so the LPR client resubmits; other open failures send ACK_FAIL.
Kernel exclusion prevents simultaneous device opens but does not by itself
provide a shared spool or guarantee job delivery. A two-client print test
on a real printer is still open.
