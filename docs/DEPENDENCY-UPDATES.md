# Firmware dependency updates

Validate updates on WR1200JS Classic Standard, SQM and IoT before promoting the same source revisions to recipient boards. Use the existing source archive and checksum manifests. Check effective config, ELF and ROMFS, service defaults, Classic controls, profile compatibility and the release bundle. Compare with verified WR1200JS behavior and document any board-specific exclusions.

Every update follows the [WR1200JS functional regression checks](WR1200JS-RELEASE-BASELINE.md#збереження-функціональності-в-кожному-оновленні). Compare the full Classic WebUI and service inventory with the previous published profile before promotion.

Start with Zapret2 v1.0.9 and Dropbear 2026.95. Validate the Zapret2 binary and Lua files from the same revision. Then review OpenSSL 3.5 LTS and the curl/QUIC dependencies as a set, followed by DoH, miniupnpd, tcpdump, PCRE2 and inadyn. Review ABI-changing upgrades independently. Nilabsent's Linux 3.4 build results provide comparison evidence for our Linux 4.4.198 recipes.

The Nilabsent upstream updates workflow checks the master revision and latest builder release hourly and on manual dispatch. It opens one repository issue per new revision and release pair. GitHub schedules can be delayed. The workflow does not import sources, change build pins, or trigger firmware builds. Update [the reviewed baseline](../configs/nilabsent-watch.json) after triage.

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

## MiniUPnPd 2.3.14 compatibility check

The [upstream release archive](https://github.com/miniupnp/miniupnp/releases/tag/miniupnpd_2_3_14)
matched SHA-256 `8f17c6a4ac9044dd50c7e37b402d8bcebeba00e6097bfa7912de0148b2f2d7de`.
A disposable source tree exposed rejected hunks in the SDK patch series
`001`, `102`, `103` and `104`. Patch `105` applied with context offsets
and fuzz. The rejects affect the cross-build and netfilter rules,
interface discovery, SSDP, NAT-PMP, SOAP and double-NAT handling.
Keep 2.3.6 in the build until those changes are reconciled on the new
source and the UPnP, NAT-PMP, PCP and port-mapping behavior passes the
corresponding profile checks.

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

## Pending DoH validation

The updated DoH candidate at `f654e55` failed to link on MIPS because
the target toolchain could not resolve its stack-protector symbols.
A standalone MIPS GCC 10.5 link probe compiled with
`-fstack-protector-strong` reproduced missing `__stack_chk_guard` and
`__stack_chk_fail`. Explicitly requesting `-lssp` also failed because the
toolchain contains no such library. The source-built toolchain configuration
has `CT_LIBC_UCLIBC_HAS_SSP` unset. A candidate with the libc runtime enabled
must prove target linkage and ROMFS compatibility before replacement.
The combined firmware verification uses the previously released DoH source
while the new candidate is checked separately. Promote the candidate only
after the target links with stack protection and passes the existing DoH
image and service checks.
This affects the dependency update candidate. The published WR1200JS
Classic release #39 already includes Standard, SQM and IoT.
[Candidate CI](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50708963428)

The [SSP toolchain run](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50747389422)
passed MIPS linkage and QEMU execution. The
[WR1200JS firmware run](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/50754948918)
uses its CI artifact to check the new DoH binary against the libc shipped
in the ROMFS of each profile. All three profiles and the bundle passed.
The independently downloaded compiler archive
`mipsel-linux-uclibc-source-candidate.tar.xz` matched the reported SHA-256
`96aef96e44acadb0e84a11acdbd164f4a5b2f3803310a70431642d31f2850b1f`. The CI artifact expires on 2026-12-28.
Before making SSP the default across boards, record the verified archive
digest and an enduring source in the existing toolchain manifest.

## Publication after all boards pass

Validate the complete dependency update batch on WR1200JS Classic Standard, SQM and IoT first. Then apply the verified updates to every board in the build catalog, document any board-specific exclusions, and verify each board's profiles and ZIP in the common bundle on main.

Once all affected boards pass and their ZIPs and SHA-256 checksums match the bundle manifest, publish the board releases together. Use the exact validated revision and write the release titles and notes in English. Include the dependency versions, CI run and scope of validation. Use the label **NOT TESTED ON HARDWARE** for builds without physical acceptance.
