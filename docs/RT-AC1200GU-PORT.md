# ASUS RT-AC1200GU — Linux 4.4.302 port

**Kernel baseline:** the canonical Builder registry selects Linux 4.4.302 for this board. Historical CI links below may point to the former `padavan-4.4.198` repository name; preserve them as evidence for those exact historical runs, not as the current build location.

**Current status (2026-12-24):** [Run #51631716220](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51631716220) built Standard, SQM and IoT with the WR1200JS recipe at `75f7797bdd5788fdb9ebd6462bd744e554b1233c`. [Sizes, SHA-256 and limits of the checks](evidence/MT7621-RECIPIENTS-2026-12-24.md).

**Earlier status (2026-12-24):** Manual main bundle run [#51606102163](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51606102163) at `e069f02921055d43da53232da66d9a07439858d1` passed the Standard, SQM and IoT ASUS image jobs and the board packager. All three profiles passed the Standard-selector, Band Steering, USB/IP, WAN reassignment, 5 GHz 802.11v, shared-service version and profile-specific image checks. The packager Artifact contains `ASUS-RT-AC1200GU-Classic-e069f029-untested.zip`, SHA-256 `46bdb64571cd851bad71175459f8ba1cabf37283d199796164406da54c4fa223`; independent verification matched all 39 SHA256SUMS rows and the three TRX hashes below. The overall all-board run failed on other board jobs, so no aggregate bundle Artifact was produced. Stock-loader acceptance, exact hardware revision and physical runtime remain unverified.
**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

## Current shared-update status — 2026-12-24

Main bundle run #51606102163 built and packaged all three ASUS profiles from `e069f029`. The per-profile final-ROMFS service-version and 5 GHz WNM reports passed, as did the Standard-selector parity comparison. The separately downloaded ASUS ZIP was independently checked against all 39 SHA256SUMS entries. Earlier service-difference observations below are historical.

The ASUS workflow also verified the retained WR1200JS service selectors and
checked the final ROMFS for Band Steering, USB/IP modules and daemons, VPN and
WG2 components, IPSet actions and page, WAN reassignment controls, and unified
service navigation. Shared-version reports for Standard, SQM and IoT include
Inadyn, curl/HTTP3, Dropbear, tcpdump, PCRE2 and OpenSSL. The images passed
these software checks. Radio operation and hardware compatibility remain
unverified.

## Provenance and hardware inputs

- Exact Padavan SDK: `c25283e915a2a00a763774dd255b14aff997285e`. Its board catalog has no RT-AC1200GU entry. The existing WR1200JS Linux 4.4 kernel configuration supplies common MT7621 and radio selectors. The new model has its own firmware config, DTS and kernel config.
- The [Nilabsent donor manifest](../.internal/firmware/reference/boards/nilabsent-padavan-ng/SOURCE.json) pins the original ASUS board header and documents the board definition's hashes. The donor declares one USB port and MT7603E/MT7612E. [OpenWrt RT-AC57U v1 support](https://lists.infradead.org/pipermail/openwrt-devel/2019-July/023648.html) documents 128 MiB of RAM and 16 MiB of SPI NOR. The [OpenWrt image recipe](https://github.com/openwrt/openwrt/blob/v24.10.5/target/linux/ramips/image/mt7621.mk) lists RT-AC1200GU as an alternate model.
- The [OpenWrt DTS](https://github.com/openwrt/openwrt/blob/v24.10.5/target/linux/ramips/dts/mt7621_asus_rt-ac57u-v1.dts) supplies GPIO identities and polarities, WAN PHY 0, LAN switch ports 1–4 and Factory EEPROM offsets `0` and `0x8000`. The current Padavan DTS maps GPIO 48, 47, 41 and 43 to the power LED, USB LED, Reset and WPS. The separate Wi-Fi LED power control and actual port ordering still need verification.
- The pinned Padavan donor `partitions.config` reserves the final 256 KiB for Storage. The candidate DTS keeps this layout and caps firmware at `0xf70000` bytes starting at `0x50000`. OpenWrt v24.10.5 instead declares Firmware as `0xfb0000` bytes starting at `0x50000` and has no separate Storage partition. These descriptions disagree about the final `0x40000` bytes; neither source establishes which map the stock bootloader on the target hardware accepts. The candidate follows the pinned Padavan donor. Bootloader and Factory partitions are marked read-only in the DTS, and the image verifier checks the selected firmware cap. This is source-level containment evidence, not proof of stock-loader acceptance.
- The Factory MAC locations reported by OpenWrt are `0xe000` and `0xe006` within Factory. OpenWrt assigns the first to LAN and the second to WAN. The ASUS staging recipe selects those offsets in the pinned SDK RC. The existing startup path reads both Factory cells into temporary NVRAM as `il0macaddr` and `il1macaddr`, then applies them to LAN and WAN. Mapping and MAC readback remain unverified on physical hardware.
- The [ASUS stock firmware](https://www.asus.com/us/supportonly/rt-ac1200gu/helpdesk_bios/) version `3.0.0.4.380.10923` was inspected without installing it. Its 12,159,264-byte TRX matches the manufacturer’s MD5 `e2b0bc4da41db38018af3cf378a1d65b`; SHA-256 is `343fd8eb1af220b4d2a20c02eb9fd220268159166a4fbaec361d5a72ee41521b`. The stock header uses the uImage magic and includes the exact model string. The stock header and payload CRCs both pass. The stock load and entry addresses are `0x80001000` and `0x8000d1d0`. Header bytes 60–63 cannot be interpreted as a Padavan-style rootfs offset because that value exceeds the stock file size. The SDK Ralink packer instead uses load address `0x81001000` for MT7621 and the linked kernel entry. These are distinct image conventions. Stock loader acceptance and installation remain unverified.

## Image and ZIP acceptance

Use the verified Standard image as the regression baseline for a new package containing three images from the same revision:

- Standard (Classic, main and guest Wi-Fi).
- SQM (Classic with CAKE/SQM, factory OFF).
- IoT (Classic with isolated 2.4 GHz ra2, following the WR1200JS profile).

Compare enabled services against the effective WR1200JS Standard, SQM and IoT configs and ROMFS. This ASUS has a physical USB port, so include USB/IP and USB printer integration in the parity audit alongside VPN, DNS, administration and network services. The older ASUS ZIP excluded USB/IP; that historical ZIP does not satisfy current parity. Confirm board-specific integration and firmware space in CI.

For each three-profile ZIP, require the matching board identity, selected flash-size limit, CRC, complete ROMFS and service gates, profile checks, Band Steering checks, and SHA-256SUMS verification. Keep the hardware limitation and the flash-map discrepancy in the guide. Carry the label **NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**. After the PR reaches `main`, create the board ZIP only through the manual Router firmware package bundle; its Actions Artifact expires after three days. Do not create a firmware Release, package, or tag.

## Build and verification

The [baseline Classic build](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50639258366) at `4b05ac2ad9` passed the uImage header and payload CRC checks and matched all 1,545 extracted ROMFS entries. The downloaded TRX is 11,410,024 bytes (firmware partition limit 16,187,392 bytes) with independently checked SHA-256 `7b3465a79247bc350dfed53843279d7a2521fe728569c81e323c48ef1be7e01c`. This image is the USB and MAC regression baseline. The release candidate includes Band Steering and has its [own CI run](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50641588875).


This board is now built by the [recipient workflow](../.github/workflows/mt7621-recipient-firmware.yml) from the WR1200JS recipe. The runs below belong to its former kernel workflow, which checked the effective config, compiled DTB, MIPS kernel and both radio modules. The [first run](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50626573974) exposed a missing conntrack event notifier required by the enabled FULLCONENAT target. The ASUS kernel configuration now selects it, and CI checks that it survives Kconfig normalization.

That workflow defined Standard, SQM and IoT builds. It checked firmware identity, flash bounds, CRC and ROMFS. It also checked the USB/IP module and userspace paths and Band Steering driver ABI and Classic integration. [Run 50667758271](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50667758271)
built all three profiles at `0da350e85a9504ef08db9f66afda776bef3747d5`.
The downloaded ZIP SHA-256 is `65d0795b2b1a2252227a113f99a9e61c0deba88d162191056ba9428ecb407afa`.
All entries listed in SHA256SUMS matched. The TRX sizes were 11,547,089 bytes
(Standard), 11,738,979 bytes (SQM), and 11,901,251 bytes (IoT).

Compared the SquashFS file lists against the corresponding profiles from the
published WR1200JS Classic build 39. All three profiles are missing the
Shadowsocks client binaries, WG2 server script, standard WireGuard tool,
VPN profile manager and service, Classic IPSet service scripts, and Classic
service catalog and IPSet pages. The comparison also found missing helper
utilities, including resolveip, od, dbus and skipd. Restoring the SDK
Shadowsocks selector is the first correction. Rebuild and compare the
resulting ROMFS entries and their UI and backend integration before admitting
the ASUS port to the common bundle.

[Run 50673710889](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50673710889)
passed the kernel and radio gates in all three profiles. Userspace preparation
stopped when the WPAD script could no longer match the original HTTP file
routing branch after Privoxy had rewritten it. Run the existing WPAD
integration before Privoxy, matching the WR1200JS recipe order.

[Правила для наступних портів за результатами CI](PORT-BUILD-REGRESSION-RULES.md).

[Run 50678230599](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50678230599)
passed Standard and SQM at `dc832e7a38`. Independently checked SHA256SUMS
for each downloaded TRX and effective config. SquashFS path comparison against
WR1200JS Classic build 39 found no missing entries in the audited executable
and Advanced WebUI directories for SQM. For Standard the only difference in
those directories was `bin/tc`. Both images restored the previously missing
Shadowsocks, WG2, VPN profiles and IPSet files. IoT stopped at the source
stage for the WG2 firewall overlay. Repeat the checks against all three
images from one later revision before release.

[Run 50681336799](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50681336799)
passed Standard, SQM and IoT from `73b0733fe88a596c923467583897c33cdf011013`.
Each image passed board identity, partition limits, header and payload CRC,
and full ROMFS comparison. Checked the downloaded ZIP independently:
SHA-256 `24b7f194e2bcc4e7e561cbc8a76552d31240f7558b273e7954e4d0c1f452d237`.
All listed hashes matched. Comparing executable and Advanced WebUI paths
against WR1200JS build 39 found only `bin/tc` missing in Standard and IoT.
The SQM variant includes it and passed the factory-OFF gate. The IoT variant
passed the Classic activation/navigation and isolated-driver build gates.
The [historical common bundle](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50685273616)
passed on `main` at `aeac05c130f54a3343d46f8a2676eec7dc8feced`, before the current SSP
toolchain version. Its ZIP is historical and is not the current delivery Artifact.

The ASUS board ZIP from run #51606102163 is software-verified. SHA-256 values
are recorded for the three profile TRX files:

- Standard — `12,516,659` bytes, `2ddb1034a05a2d080d2c67538949e4802bac2cb9a41041e3f473c32faf527474`.
- SQM — `12,689,947` bytes, `91fed975444fad113d34cb950ca201f01e30929ea79851259f5dd263b8e9e5bd`.
- IoT — `12,859,177` bytes, `91a377a0e4fca59a317ee93a8198d0e58d9c5d9d818b77337c47de046683da15`.

The overall bundle run failed on other board jobs, so the final combined
Artifact is unavailable. Firmware Releases, Packages and tags are not created.

## Compiler cache

The standalone workflow and the Router firmware bundle call the same ASUS
matrix. Each profile restores and saves its own compiler cache, keyed by runner
architecture, pinned SDK, toolchain manifest and profile. GitHub recorded
separate cache entries from run `50673441962` and subsequent access to all
three entries during run `50673710889`. The branch cache is scoped to the
branch. The first run on `main` can start cold, then populate caches for
subsequent bundle runs. Compiler cache hits are reported separately from the
board ZIP reuse in the common bundle manifest.

## Using the Classic profiles

**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

- **Standard:** main and guest Wi-Fi.
- **SQM:** CAKE is OFF by default. Configure bandwidth and explicitly enable SQM in the Classic traffic settings if needed.
- **IoT:** open **Wireless → IoT (2.4 GHz)**. Set the desired state, SSID or password and choose **Apply**. Wait for the result, then choose **Commit** to persist the profile. Reconnect clients after credentials change. When editing main or guest settings on the shared 2.4 GHz radio, save them and reboot to apply. If the IoT status is unknown, refresh and check the current state before retrying.

Verify the package against SHA256SUMS before selecting the model and profile. Stock loader acceptance and installation remain unverified.
