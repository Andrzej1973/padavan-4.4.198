# Firmware dependency updates

Validate updates on WR1200JS Classic Standard, SQM and IoT before promoting the same source revisions to recipient boards. Use the existing source archive and checksum manifests. Check effective config, ELF and ROMFS, service defaults, Classic controls, profile compatibility and the release bundle. Compare with verified WR1200JS behavior and document any board-specific exclusions.

Every update follows the [WR1200JS functional regression checks](WR1200JS-RELEASE-BASELINE.md#збереження-функціональності-в-кожному-оновленні). Compare the full Classic WebUI and service inventory with the previous published profile before promotion.

Start with Zapret2 v1.0.9 and Dropbear 2026.95. Validate the Zapret2 binary and Lua files from the same revision. Then review OpenSSL 3.5 LTS and the curl/QUIC dependencies as a set, followed by DoH, miniupnpd, tcpdump, PCRE2 and inadyn. Review ABI-changing upgrades independently. Nilabsent's Linux 3.4 build results provide comparison evidence for our Linux 4.4.198 recipes.

The Nilabsent upstream updates workflow checks the master revision and latest builder release hourly and on manual dispatch. It opens one repository issue per new revision and release pair. GitHub schedules can be delayed. The workflow does not import sources, change build pins, or trigger firmware builds. Update [the reviewed baseline](../.internal/firmware/dependencies/manifests/nilabsent-watch.json) after triage.

## Dropbear 2026.95 candidate

The official source archive SHA-256 is `931b8ed5e8f5493951af656bf0e52164e7cc49a073f8942fabb580472680ad36`.
The SDK's existing firmware patch no longer applies cleanly. The new
upstream release already defaults to disabled DH group14 SHA-1.
Keep the existing host-key paths under `/etc/storage/dropbear` and the
disabled MOTD when adapting the recipe. Check the multicall binary, the
existing ROMFS command links, the SSH service and its saved settings in
WR1200JS before changing shared source pins. Update the distribution notice
checks to cover the license files from the exact selected archive.
[Dropbear 2026.95](https://github.com/mkj/dropbear/releases/tag/DROPBEAR_2026.95)

## WR1200JS build 44 verification

[CI build 44](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50703617708)
compiled Standard, SQM and IoT from `0bcf2bcfa71cac4c17a16c2288b8d436d15c21cc`
with Dropbear 2026.95. The downloaded ZIP passed the archive CRC check, and
its three TRX files match `SHA256SUMS`. The ZIP SHA-256 is
`adad29c7c6d19c89348d8704ed637e5ca789df83478f48c84691adc843f6795f`.
The SquashFS was extracted from each downloaded TRX. Standard, SQM and
IoT contain byte-identical MIPS `dropbearmulti` binaries identifying
themselves as 2026.95 (424,448 bytes, SHA-256
`f4abbc866532ac66acdf0223b86887a2badada270d68cd4ff87fe0152b9f466f`).
The installed `ssh`, `scp`, `dropbearkey` and `dropbear` links point to
that binary in all three images. This is image and archive evidence. The release ZIP packer now also checks
and includes the distribution notices from the exact Standard and SQM build
artifacts, inherited by the IoT image.

## MiniUPnPd 2.3.14

The [upstream release archive](https://github.com/miniupnp/miniupnp/releases/tag/miniupnpd_2_3_14)
has SHA-256 `8f17c6a4ac9044dd50c7e37b402d8bcebeba00e6097bfa7912de0148b2f2d7de`.
[One patch](../.internal/firmware/overlay/padavan-4.4/ports/miniupnpd/padavan.patch) replaces the five
SDK patches of 2.3.6:

- Port mappings still work behind a provider NAT. Upstream turned this into the
  `ext_allow_private_ipv4` option, which rc now writes.
- Rules still carry no interface name, so a mapping also works from the LAN
  through the external address.
- The lease file is still reloaded on `SIGUSR1` after a firewall restart.
- The interface watcher, port-in-use check, IGDv2 and IPv6 stay disabled, as in
  the 2.3.6 build.
- The daemon is compiled with stack protection, which the SDK patch had removed.

[The behaviour test](../tools/check-miniupnpd-runtime.py) runs UPnP, NAT-PMP and
PCP requests against a host build in network namespaces, with a private and a
public WAN address. All 34 checks passed in
[run 51631445181](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51631445181).
It does not cover the MIPS binary on a device: port mapping on a physical router
is NOT TESTED. On 2026-12-25 Daria decided to merge the update and ship it before
that test; the release notes say so.

CVE-2026-107159 affects builds with `--strict`, which this firmware does not use.

## PCRE2 10.50 local validation

The WR1200JS Privoxy recipe verified and extracted the official
[PCRE2 10.50 archive](https://github.com/PCRE2Project/pcre2/releases/tag/pcre2-10.50).
A host build using the firmware's 8-bit, Unicode, shared/static and no-JIT
options passed all three upstream tests (`pcre2posix_test`, `RunTest`,
`RunGrepTest`). The target MIPS ELF, Privoxy configuration and ROMFS
remain separate checks.

## tcpdump 4.99.7 compatibility check

The [upstream tcpdump archive](https://www.tcpdump.org/release/tcpdump-4.99.7.tar.gz)
matched SHA-256 `8be364e28d3b745ef1459b385cd2f4bc0e1ebad7a5d2ebdf70071d6c9b5b9a54`.
Its LICENSE is byte-for-byte identical to the distributed 4.99.4 notice.
Applying the SDK patches on a disposable tree failed in the configure
probe and in the reduced build's PPP, TCP and UDP decoders. The rebased
patch now applies without fuzz, and a compact host build with libpcap
1.10.4 read the upstream TCP, DHCP and DNS fixtures. The WR1200JS candidate
stages tcpdump 4.99.7 with the same libpcap. MIPS image size, executable
version and diagnostic capture behavior still require verification.

## Current SSP toolchain

The missing stack-protection runtime was addressed by the source-built MIPS
toolchain in
[toolchain-source-ssp-v2](https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/toolchain-source-ssp-v2).
Its source build passed target linkage and QEMU user-mode checks. The compiler
archive SHA-256 is
380c54685f82c7956d076712dac716885cbe7ceb1ab48b6d55c8d80e088e9f44.
Every current and future firmware workflow now selects this pin. The previous
compiler Release pages were removed, while their tags and dated evidence remain
in Git history.

The WR1200JS recipe links DoH with the SSP runtime and verifies the executable
against the uClibc shipped in each profile. The shared main bundle and all
board release packagers check the toolchain receipt before packaging.
Recipient workflows now call the pinned Inadyn 2.13.0 preparer. A shared
final-ROMFS gate checks OpenSSL 3.5.10, curl 8.24.0, Inadyn 2.13.0,
Dropbear 2026.95 and tcpdump 4.99.7 according to each effective profile
configuration. It checks the HTTP/3 marker when QUIC is enabled and PCRE2
10.50 when DNSMasq regex is enabled. Release ZIPs include the report from each
profile image.

## Shared software updates included in the replacement builds

The SSP-based build set updates OpenSSL to 3.5.10, curl to 8.24.0 with QUIC,
nghttp2 to 1.71.0, nghttp3 to 1.20.0, ngtcp2 to 1.27.0, PCRE2 to 10.50,
Inadyn to 2.13.0, Dropbear to 2026.95 and tcpdump to 4.99.7. The reviewed
Zapret2 source snapshot is included. Each profile's image report and release
notes record its source revision, compiler receipt and TRX hashes.
Mi Mini retains its own feature profile with QUIC and tcpdump disabled. Its
current workflow stages the common OpenSSL, curl, Inadyn and Dropbear versions
and verifies the final image.

MiniUPnPd 2.3.14 is part of the recipe of all boards; see [its section](#miniupnpd-2314).

The older WR1200JS #39 and Mi Mini #92 public images were built before the
current compiler. The previous R4 #102, ASUS #102, SNR #102 and Xiaomi 3G v2 #1
Release pages were removed during the migration. Manual package build numbers
continue after the retained historical Git tags; the new package workflow does
not create firmware tags or Release pages.

## Manual package generation after board checks pass

Run router-firmware-bundle.yml manually from main. `rebuild_all` defaults to
true. The board-specific packagers create the ZIPs after checking the exact
source revision, image reports, ZIP CRC and SHA-256 files. The aggregate job
collects the ZIPs with a manifest and `SHA256SUMS` into the temporary
`router-firmware-bundle` Actions artifact, retained for three days. Download
and save it locally before expiry. The workflow does not create firmware
GitHub Releases, Packages or tags. Hardware labels and runtime evidence remain
inside each board package and distinguish image checks from physical testing.
