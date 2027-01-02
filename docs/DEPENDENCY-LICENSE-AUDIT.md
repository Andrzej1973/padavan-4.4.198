# Dependency license audit

**Review date:** 2026-12-31

**Registry:** [`sources.lock.json`](../.internal/firmware/dependencies/sources.lock.json)

## Result

The source lock contains **41** source records:

| Disposition | Count | Meaning |
| --- | ---: | --- |
| Identified | 22 | A project-level SPDX expression was identified from pinned source notices or upstream project evidence. This is not a legal-compliance certification. |
| Partial | 16 | A baseline or selected component licenses are identified, but package/tree closure or notice-to-binary mapping still requires review. |
| Pending | 0 | No reliable license scope has yet been established. |
| Excluded | 3 | Explicitly restricted or owner-excluded sources are outside this active review. Exclusion does not imply redistribution permission or clearance. |

Preserving a `COPYING`, `LICENSE` or `NOTICE` file proves that a notice was retained, not that every file in an archive has been inventoried or that firmware distribution satisfies every license obligation. The active SSP source build publishes three separately pinned assets (the compiler candidate plus build-source and package-source archives); the latter two were missing from the first source-lock inventory and are now tracked independently.

## Source-by-source disposition

| Source ID | Review | SPDX expression | Scope / remaining work |
| --- | --- | --- | --- |
| `usb-modeswitch` | identified | `GPL-2.0-or-later` | Upstream program license is GPL-2.0-or-later; retain COPYING in source and binary redistributions. |
| `usb-modeswitch-data` | identified | `GPL-2.0-or-later` | The data package is published under GPL-2.0-or-later; its pinned COPYING file is retained. |
| `project-history` | partial | `not assigned` | Pinned historical overlay with verified SPDX labels and selected file-level grants. Files without explicit grants still require provenance and attribution review. |
| `padavan-kernel-userspace-base` | partial | `not assigned` | The pinned Linux 4.4.x COPYING confirms a GPL-2.0-only kernel baseline; the broader Padavan record also contains userspace, libraries and vendor additions, so no tree-wide SPDX expression is safe. |
| `nilabsent-package-and-mt7620-radio-donor` | excluded | `not assigned` | Excluded from active clearance after the pinned Ralink RT2860/RT_WIFI source header was found to describe unpublished/confidential trade-secret code and require prior written consent for alteration. No redistribution permission was verified; exclusion is not clearance. |
| `mt7628-vendor-radio-donor` | excluded | `not assigned` | Excluded from active clearance after the pinned MediaTek MT7628 source header was found to describe unpublished/confidential trade-secret code and require prior written consent for alteration. No redistribution permission was verified; exclusion is not clearance. |
| `pcre2` | partial | `not assigned` | PCRE2 main library uses BSD-3-Clause WITH PCRE2-exception; optional JIT compiler is separately BSD-2-Clause. Record both scopes for archive/binary redistribution. |
| `c-ares-security-update` | identified | `MIT` | Pinned c-ares source identifies the MIT license; retain LICENSE.md with source and binary redistributions. |
| `ntfs-3g-security-update` | partial | `not assigned` | NTFS tools/driver and fuse-lite library have different GPL/LGPL notices. Preserve COPYING and COPYING.LIB; verify exact LGPL version and which components are shipped in the firmware before recording a combined SPDX expression. |
| `miniupnpd-update` | identified | `BSD-3-Clause` | MiniUPnP upstream declares BSD-3-Clause; retain the archive LICENSE notice. |
| `inadyn-wr1200js-candidate` | identified | `GPL-2.0-or-later` | In-a-Dyn upstream source headers and COPYING use GPL version 2 or, at the user's option, any later version. |
| `pcre2-wr1200js-candidate` | partial | `not assigned` | PCRE2 main library uses BSD-3-Clause WITH PCRE2-exception; optional JIT compiler is separately BSD-2-Clause. Record both scopes for archive/binary redistribution. |
| `https-dns-proxy-wr1200js-candidate` | identified | `MIT` | The upstream LICENSE is MIT and is preserved in the archive and repository license evidence directory. |
| `https-dns-proxy-donor-archive` | identified | `MIT` | The preserved donor archive is accompanied by the same upstream MIT notice retained at sources/licenses/https-dns-proxy-LICENSE. |
| `mbedtls` | identified | `Apache-2.0 OR GPL-2.0-or-later` | Mbed TLS 2.28.8 is dual-licensed; preserve the complete LICENSE and make the selected license path explicit for downstream distributions. |
| `libqrencode` | identified | `LGPL-2.1-or-later` | Pinned libqrencode source states LGPL-2.1-or-later; preserve COPYING and comply with the applicable library relinking/source obligations. |
| `wireguard-tools-build-archive` | identified | `GPL-2.0-only` (package baseline) | Preserve COPYING and the distinct MIT, dual-license and LGPL notices carried by individual inputs. |
| `amneziawg-tools-build-archive` | identified | `GPL-2.0-only` (COPYING baseline) | The archive carries GPLv2 COPYING, while `src/wg.c` offers GPLv2 or MIT. Other file-level grants include MIT and LGPL-2.1-or-later. |
| `mipsel-linux-uclibc-ssp-toolchain` | partial | `not assigned` | The active SSP build log identifies crosstool-NG 1.26.0, GCC 10.5.0, uClibc-ng 1.0.48, binutils 2.40, GDB 13.2 and support packages. Some component licenses are identified and notices are staged under `share/licenses`, but notice-to-package/binary mapping is incomplete; no umbrella SPDX expression is safe. |
| `mipsel-linux-uclibc-ssp-build-sources` | partial | `not assigned` | SHA-pinned source bundle for crosstool-NG 1.26.0, uClibc-ng 1.0.48, Linux 4.4.198 input and the build recipe; exact sources are retained, but full per-component notice review remains open. |
| `mipsel-linux-uclibc-ssp-package-sources` | partial | `not assigned` | SHA-pinned package-source cache contains GMP 6.2.1, MPFR 4.2.1, MPC 1.2.1, Expat 2.5.0, ncurses 6.4, binutils 2.40, GCC 10.5.0 and GDB 13.2; multiple notice scopes remain to be mapped per package. |
| `vlmcsd-svn1113-build-archive` | excluded | `not assigned` | License inventory intentionally omitted at repository-owner direction. This is an administrative exclusion, not a finding that redistribution is permitted. |
| `eudev-evidence-build-archive` | partial | `not assigned` | The root COPYING contains GPLv2. The libudev target and shared utility sources carry LGPL-2.1-or-later and two distinct dedication notices. See the component review below. |
| `dropbear-build-source` | partial | `not assigned` | Dropbear's root notice is MIT-style, but the archive also contains LibTomCrypt, LibTomMath, OpenSSH, PuTTY and TweetNaCl-derived code with distinct notices. Do not assign one SPDX expression to the complete archive. |
| `dropbear-wr1200js-candidate` | partial | `not assigned` | Dropbear's root notice is MIT-style, but the archive also contains LibTomCrypt, LibTomMath, OpenSSH, PuTTY and TweetNaCl-derived code with distinct notices. Do not assign one SPDX expression to the complete archive. |
| `openssl35-wr1200js-candidate` | partial | `not assigned` | OpenSSL 3.5.10 main project is Apache-2.0; the source archive also retains a separate Text-Template Perl component license, so the complete archive is multi-component. |
| `curl-wr1200js-candidate` | identified | `curl` | The curl source uses its curl-specific MIT-style license (SPDX identifier curl); retain COPYING. |
| `nghttp2-wr1200js-candidate` | identified | `MIT` | nghttp2 is MIT-licensed; retain COPYING. |
| `ngtcp2-wr1200js-candidate` | identified | `MIT` | ngtcp2 is MIT-licensed; retain COPYING. |
| `nghttp3-wr1200js-candidate` | identified | `MIT` | nghttp3 is MIT-licensed; retain COPYING. |
| `tcpdump-wr1200js-candidate` | identified | `BSD-3-Clause` | Pinned tcpdump source contains the three-condition BSD license. The previous missing license_inventory_status field is corrected; keep LICENSE in redistributed source/binaries. |
| `tcpdump-build-source` | identified | `BSD-3-Clause` | The preserved tcpdump 4.99.4 LICENSE contains the three-condition BSD terms; the repository also retains a notice copy for tcpdump/libpcap. |
| `dosfstools-build-source` | identified | `GPL-3.0-or-later` | The dosfstools project declares GPL version 3 or later; preserve COPYING. |
| `inadyn-build-source` | identified | `GPL-2.0-or-later` | In-a-Dyn upstream source uses GPL version 2 or any later version; preserve COPYING. |
| `miniupnpd-build-source` | identified | `BSD-3-Clause` | MiniUPnP upstream declares BSD-3-Clause; preserve LICENSE. |
| `getdns-build-source` | partial | `not assigned` | The getdns project identifies the New BSD license, but this archive also bundles Stubby, jsmn and yxml. Their separate COPYING/LICENSE files must be reviewed as components, not assumed covered by the root license. |
| `libyaml-build-source` | identified | `MIT` | LibYAML 0.2.5 is MIT-licensed; preserve License. |
| `privoxy-build-source` | partial | `not assigned` | Privoxy core is GPL-licensed; the archive also carries LICENSE.GPLv3 and a separate docbook2man COPYING notice. Confirm exactly which helper content is redistributed or built before assigning a package-wide SPDX expression. |
| `ndisc6-build-source` | identified | `GPL-2.0-only` (package baseline) | Preserve COPYING and the distinct GPL-2.0-only OR GPL-3.0-only grant in the common ndisc6/rdisc6 translation unit. |
| `zerotier-one-build-source` | partial | `not assigned` | The main ZeroTier agent tree is MPL-2.0, but LICENSE.txt excludes ext/ and nonfree/. Those subtrees retain separate terms; confirm that the build and redistribution scope excludes or separately clears them. |
| `tp-link-wr840n-v4-gpl` | partial | `not assigned` | Registered OEM reference with separate SDK and U-Boot notices. RT2860v2 alteration terms and correspondence to the retail radio module remain unresolved. |

## Source-to-firmware cross-reference

Join the source IDs below to [the source lock](../.internal/firmware/dependencies/sources.lock.json) for the upstream URL, exact version or Git revision, SHA-256 where recorded, archive or release asset locator, and registered notice paths. The disposition table above supplies the scoped SPDX result; an unassigned expression remains open. Git revisions identify source trees, while archive SHA-256 values identify the stored archive bytes.

The path counts come from listing the embedded SquashFS of all 43 images in [bundle run 52954617642](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52954617642), revision `e36a656d34a761ccee587c2c5d20187de38d68c2`. Board ZIPs were checked against the aggregate manifest before inspecting their TRX or TP-Link update images. The recovery wrapper was excluded because it carries the same firmware payload. A path count records presence and can include a symlink. Exact source attribution also requires the preparation recipe, version evidence or a link record. A dash means no standalone path was counted.

| Source ID | Role | Observed ROMFS path and image count | Attribution and remaining component review |
| --- | --- | --- | --- |
| `usb-modeswitch` | Target tool | `/bin/usb_modeswitch` (33/43) | The build stages the pinned 2.6.3 source archive. Its C source defines the 2.6.2 banner found in all shipped copies. |
| `usb-modeswitch-data` | Target data | `/etc_ro/usb_modeswitch.d` (33/43) | All nine selected rules match the 20261111 archive in each image. The combined directory also contains SDK rules with separate provenance. |
| `project-history` | Historical import | — | No separate build/ROMFS attribution established for the historical import. |
| `padavan-kernel-userspace-base` | Target SDK | `/bin/busybox` (43/43) | The Linux kernel is outside SquashFS; BusyBox is only one output. Enumerate and audit enabled base packages independently. |
| `nilabsent-package-and-mt7620-radio-donor` | Target radio donor | Kernel payload (8/43 for RT2860v2) | The MT7620 recipe imports and adapts the pinned RT2860v2 tree; effective kernel configs select it built-in. Excluded from license clearance. |
| `mt7628-vendor-radio-donor` | Target radio donor | `/lib/modules/4.4.302/kernel/drivers/net/wireless/mediatek/mt7628_ap/mt7628_ap.ko` (4/43) | The MT7628 recipe checks the donor commit and both Git subtree IDs before staging. Excluded from license clearance. |
| `pcre2` | Diagnostic target build input; preserved archive | — | The explicit candidate job compiles 10.49 into a diagnostic artifact. The inspected firmware uses 10.50. |
| `c-ares-security-update` | Target library | `/lib/libcares.so.2.19.8` (40/43) | The preparation recipe stages 1.34.9 and disables c-ares tools. |
| `ntfs-3g-security-update` | Target tool with internal libraries | `/sbin/ntfs-3g` (32/43) | All 32 ELFs show 2026.11.30 and depend dynamically only on libc. The pinned recipe links internal fuse-lite and libntfs-3g. |
| `miniupnpd-update` | Target daemon | `/usr/bin/miniupnpd` (43/43) | The preparation recipe stages 2.3.14. |
| `inadyn-wr1200js-candidate` | Target daemon | `/bin/inadyn` (43/43) | The preparation recipe selects 2.13.0. |
| `pcre2-wr1200js-candidate` | Target libraries | `/lib/libpcre2-8.so.0.17.0` (41/43) | Target API reports PCRE2 10.50 and JIT disabled in all 41 primary shared libraries. The POSIX wrapper and archive notices have separate scope. |
| `https-dns-proxy-wr1200js-candidate` | Target daemon | `/usr/sbin/https_dns_proxy` (40/43) | All 40 ELFs embed the `f654e55` marker selected by the active preparation recipe. |
| `https-dns-proxy-donor-archive` | Preserved donor and alternate recipe input | — | The recipe's default alternate archive is `0ba0525`. No inspected daemon carries its `donor-archive-d3723d0e` marker. |
| `mbedtls` | Target libraries | `/lib/libmbedtls.so.2.28.8` (40/43) | Also maps to libmbedcrypto and libmbedx509 at the same version; audit the selected dual-license option. |
| `libqrencode` | Target tool | `/usr/bin/qrencode` (41/43) | Audit linkage and LGPL relinking obligations for the library. |
| `wireguard-tools-build-archive` | Target tools and linked sources | `/usr/libexec/wrvpn/wg` (41/43) | The [profile build](../tools/vpn-profiles/Makefile) also compiles upstream sources into `validate-wg` and `readback-wg`. |
| `amneziawg-tools-build-archive` | Target tools and linked sources | `/usr/libexec/wrvpn/awg` (41/43) | The [profile build](../tools/vpn-profiles/Makefile) also compiles upstream sources into `validate-awg` and `readback-awg`. The kernel module has separate provenance. |
| `mipsel-linux-uclibc-ssp-toolchain` | Build host and target runtime | `/lib/libuClibc-1.0.48.so` (43/43) | Host compiler stays out of ROMFS; target loader and libgcc_s also ship. Complete per-library notices and exceptions. |
| `mipsel-linux-uclibc-ssp-build-sources` | Preserved toolchain source | — | Used to reconstruct the toolchain; distinguish source inputs and runtime copied from the installed toolchain. |
| `mipsel-linux-uclibc-ssp-package-sources` | Preserved toolchain source | — | Per-package audit must separate host tools from GCC target runtime. |
| `vlmcsd-svn1113-build-archive` | Target daemon | `/usr/bin/vlmcsd` (40/43) | Administrative exclusion does not clear the observed binary for redistribution. |
| `eudev-evidence-build-archive` | Target shared library | `/lib/libudev.so.1.6.3` (32/43) | The installed Builder recipe pins the exact eudev archive and copies this library. Shared utility notice closure remains open. |
| `dropbear-build-source` | Older preserved input | — | Keep 2024.85 and 2026.95 attribution separate. |
| `dropbear-wr1200js-candidate` | Target SSH suite | `/usr/bin/dropbearmulti` (43/43) | Also inspect applet links and code from LibTomCrypt, LibTomMath, OpenSSH, PuTTY and TweetNaCl. |
| `openssl35-wr1200js-candidate` | Target libraries and build helper | `/lib/libssl.so.3` (42/43) | libcrypto.so.3 shares this source; Text-Template notice is separate from target-library attribution. |
| `curl-wr1200js-candidate` | Target tool and library | `/lib/libcurl.so.4.8.0` (42/43) | Check /usr/bin/curl separately for profiles that only install libcurl. |
| `nghttp2-wr1200js-candidate` | Target static library | — | WR1200JS CI records creation of `libnghttp2.a` from 1.71.0. Final libcurl link-map coverage remains open. |
| `ngtcp2-wr1200js-candidate` | Target static library | — | WR1200JS CI records creation of `libngtcp2.a` from 1.27.0. Final libcurl link-map coverage remains open. |
| `nghttp3-wr1200js-candidate` | Target static library | — | WR1200JS CI records creation of `libnghttp3.a` from 1.20.0. Final libcurl link-map coverage remains open. |
| `tcpdump-wr1200js-candidate` | Target tool | `/usr/sbin/tcpdump` (40/43) | All 40 ELFs carry the 4.99.7 version marker and dynamically require `libpcap.so.1`. Its separate SDK source is mapped below. |
| `tcpdump-build-source` | Older preserved input | — | Do not infer 4.99.4 from the filename of the compiled binary. |
| `dosfstools-build-source` | Target tools | `/sbin/dosfsck` (32/43) | Record aliases separately from real binaries. |
| `inadyn-build-source` | Older preserved input | — | Current preparation explicitly selects 2.13.0 instead of this 2.12.0 record. |
| `miniupnpd-build-source` | Older preserved input | — | Current preparation explicitly selects 2.3.14 instead of this 2.3.6 record. |
| `getdns-build-source` | Target daemon and link inputs | `/usr/sbin/stubby` (40/43) | The pinned build links getdns statically. Its object list compiles jsmn and yxml; final object retention remains open. |
| `libyaml-build-source` | Target static library | `/usr/sbin/stubby` (40/43) | The recipe requires `libyaml.a`, and the Stubby target links LibYAML. All observed binaries carry YAML parser identifiers without a dynamic LibYAML dependency. |
| `privoxy-build-source` | Target daemon and data | `/usr/sbin/privoxy` (41/43) | All 41 copies identify version 4.2.0 and dynamically require both PCRE2 libraries, zlib and libc. The archive's docbook2man utility belongs to the documentation build. |
| `ndisc6-build-source` | Target tools | `/usr/bin/ndisc6` (41/43) | Also audit /usr/bin/rdisc6 and any applet aliases. |
| `zerotier-one-build-source` | Target daemon and tools | `/usr/bin/zerotier-one` (40/43) | Also check CLI links and identify which ext/ and nonfree/ objects actually enter the executable. |
| `tp-link-wr840n-v4-gpl` | Pinned external reference | — | No Builder workflow consumes this archive. Review the SDK, U-Boot and radio scopes separately. |

### Evidence boundaries

- The [bundle №54 coverage matrix](evidence/BUNDLE-54-DEPENDENCY-COVERAGE.md) lists the exact Builder IDs, profiles and image SHA-256 values behind the observed path counts.

- [Pinned c-ares and NTFS-3G staging](../tools/prepare-security-sources.py), [MiniUPnPd staging](../tools/prepare-miniupnpd.py) and [Inadyn staging](../tools/prepare-inadyn.py) identify the source archives used by the recipient recipe. [Shared service version checks](../tools/check-shared-service-versions.py) provide additional binary evidence for selected dependency versions.
- The source lock covers pinned inputs, including archives kept only for preservation. It does not enumerate every leaf of the SDK or toolchain source bundles. The separate [nested-archive manifest](../.internal/firmware/dependencies/manifests/wr1200js-nested-source-archives.json) contains additional archive and notice evidence.
- Static linkage, the kernel payload, built-in drivers and host-only build tools cannot be established from a SquashFS pathname list. Keep their attribution open until the build or linker evidence identifies the relevant objects and notices.
- A top-level notice only covers its documented scope. An observed binary associated with a partial or excluded source still needs component-level review before any redistribution decision.

### Historical import scope

GitHub resolves the [pinned historical commit](https://github.com/Andrzej1973/padavan-classic-builder/tree/ad5ab44cfc4e021027c9cfbbd1679324e86d929f) to tree `c62c6d9acb80de0213f85c82bf350babb9fc81b3`. Its complete recursive inventory contains 175 blobs and 70 directories. The tree is a Builder-era overlay with workflows, build profiles, scripts and documentation. The build SDK is tracked separately in the source lock.

The recursive search for standalone LICENSE, LICENCE, COPYING, COPYRIGHT and NOTICE files found one match, [the historical EoIP candidate's COPYING](https://github.com/Andrzej1973/padavan-classic-builder/blob/ad5ab44cfc4e021027c9cfbbd1679324e86d929f/overlay/padavan-4.4/candidates/eoip/COPYING), Git blob `d511905c1647a1e311e8b20d5930a37a9c2531cd`. It contains GPLv2 text. This notice identifies evidence within the candidate directory. The remaining historical files still need file-header and upstream comparison before assigning grants or attributing current firmware outputs to that import.

At Builder revision `0bc40ef6e0f49c2a992e5b0a46302fd0d50fde88`, comparison by Git blob ID found byte-identical copies at different paths for 89 of the 175 historical file entries. The remaining 86 have no exact blob match in that revision, which leaves open whether edited descendants remain. Of the 150 historical overlay entries, 82 match exactly. Nine of ten historical EoIP candidates and support files match under the current candidate directory, including `COPYING` and `UPSTREAM.txt`. The current `eoipcr.c` differs.

The [EoIP integration recipe](../.internal/firmware/overlay/padavan-4.4/scripts/integrate-eoip.py) copies the preserved kernel sources into the prepared SDK and builds the controller from the candidate sources and Builder helpers when enabled. The declared outputs are the kernel module and `/usr/bin/eoip-ctl`, `/usr/bin/eoip-service` and `/usr/bin/wr-eoip-boot`. The [WR1200JS evidence run 53103224811](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/53103224811) reports `eoip_excluded_verified: true` for its built profile, so that run verifies exclusion only. The historical `UPSTREAM.txt` describes a compile-only candidate and does not describe the current opt-in integration.

The [recorded upstream EoIP revision](https://github.com/bbonev/eoip/tree/ac996b337f2798f7db00f34317d147b7ecce61db) matches the Builder's `COPYING`, `unified/eoip.c` and `libnetlink.c` by Git blob ID. The kernel source declares `MODULE_LICENSE("GPL")`; the upstream COPYING supplies the GPLv2 text. The Builder's `eoipcr.c` differs from the upstream file. Review that file's changes and the Builder helpers independently before licensing an enabled image.

A direct SquashFS inventory of all 43 images in [bundle №54](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52954617642) found none of `eoip.ko`, `eoip-ctl`, `eoip-service` or `wr-eoip-boot`. The current profile tree has an affirmative `CONFIG_FIRMWARE_INCLUDE_EOIP=y` only in the preserved Mi Mini reference config. This evidence establishes the absence of the expected installed EoIP files in bundle №54. It does not establish the binary or notice inventory for a custom profile that enables EoIP.

A file-level scan fetched all 175 blobs at the pinned historical revision and matched each download against its Git blob ID. Three files carry explicit SPDX labels: AmneziaWG `compat/compat.h` (`GPL-2.0`), its compatibility `chacha.h` (`GPL-2.0 OR MIT`) and `trunk/user/rc/vpn_wireguard.c` (`GPL-2.0-or-later`), with paths relative to the historical overlay. The other 172 blobs have no explicit SPDX label. A separate prose scan found GPL notices in the EoIP sources, the IMQ patch and USB/IP `usbip_network.c`. The EoIP `libnetlink.c`, `unified/eoip.c`, `unified/eoip_keepalive.h` and `unified/eoip_proto.h` expressly permit GPLv2 or later, as does `usbip_network.c`. The imported tree remains mixed-scope. The project-history lock record is partial because these findings identify individual grants while provenance and license coverage for the remaining files remains open.

### Older archives and their consumers

The [source seeder](../tools/prepare-owned-build-dependencies.py) can stage the older nested archives according to its profile selectors. The [firmware workflow](../.github/workflows/build-padavan-4.4-wr1200js.yml) selects newer sources during preparation. Staging an archive in the SDK does not establish that it was compiled into a firmware image.

| Older source-lock input | Remaining consumer or role | Verified active version in bundle №54 |
| --- | --- | --- |
| PCRE2 10.49 | The explicit `run_candidate_checks` / `candidate_scope=all` job fetches the pinned archive, cross-compiles it and uploads diagnostic libraries under `pcre2-candidate`. The normal Privoxy-enabled workflow stages 10.50 instead. | 10.50 in 41 profiles; absent in 2 |
| Dropbear 2024.85 | Seedable SDK input and baseline expected by the preparation script. The workflow stages 2026.95 ahead of compilation. | 2026.95 in all 43 profiles |
| tcpdump 4.99.4 | Seedable SDK input. The workflow stages 4.99.7; the preserved 4.99.4 notice is reused because the notice bytes match tcpdump 4.99.7 and libpcap 1.10.4. | 4.99.7 in 40 profiles; absent in 3 |
| Inadyn 2.12.0 | Seedable SDK input. The preparation script stages 2.13.0. | 2.13.0 in all 43 profiles |
| MiniUPnPd 2.3.6 | Seedable SDK input and baseline expected by the preparation script. The workflow stages 2.3.14. | 2.3.14 in all 43 profiles |

These results join the five selectors and preparation paths to all 43 successful `shared-service-versions.json` reports in the checksum-verified board ZIPs. Retain the distinct archive hashes and notice records for preserved and diagnostic inputs.

### Compiled components and notice scope

The [PCRE2 target recipe](../.internal/firmware/overlay/padavan-4.4/ports/privoxy/libpcre2/Makefile) passes `--disable-jit`. A MIPS probe under QEMU opened each of the 41 packaged `libpcre2-8.so.0.17.0` files and called `pcre2_config_8`. All returned `10.50 2026-12-14` and `PCRE2_CONFIG_JIT=0`. The core's scoped expression is `BSD-3-Clause WITH PCRE2-exception`. Retain the distinct BSD-2-Clause JIT and SLJIT notices for the preserved archive. The 16 board ZIPs carrying PCRE2 contain `Notices/pcre2-10.50-LICENCE.md`. This probe verifies the packaged primary shared library's build configuration under emulation.

The packaged `curl --version` also ran under QEMU in all 42 profiles carrying curl. All reported curl/libcurl 8.24.0, OpenSSL 3.5.10, zlib 1.3.1 and nghttp2 1.71.0. Forty additionally reported ngtcp2 1.27.0 and nghttp3 1.20.0. Together with the ELF dependency list and the static-library build metadata, these results identify the compiled HTTP libraries used by those packaged curl binaries. They leave per-object link-map coverage open.

The [bundle №54 artifacts](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52954617642) include generated HTTP library build metadata for Standard, SQM and IoT on WR1200JS. They contain cross-archiver commands for the three static HTTP libraries. The 43 per-image shared-service reports record the HTTP/3 marker in 40 profiles. Across all 42 images containing `libcurl.so.4.8.0`, ELF dynamic dependencies list OpenSSL, zlib and libc. This verifies absence of separate dynamic nghttp2, ngtcp2 and nghttp3 dependencies. The archived curl Makefile sample does not contain the final linker invocation, so these checks cannot identify the exact archive members retained in each libcurl.

The nghttp2, nghttp3 and ngtcp2 archives tracked at the bundle revision match the following SHA-256 values. The last column identifies the top-level `COPYING` member from each archive.

| Archive | Archive SHA-256 | COPYING SHA-256 |
| --- | --- | --- |
| `nghttp2-1.71.0.tar.xz` | `c0f55121d88650e4b9227aec28cebaf664d2417ca60fe70be0f8d38829f52116` | `6b94f3abc1aabd0c72a7c7d92a77f79dda7c8a0cb3df839a97890b4116a2de2a` |
| `nghttp3-1.20.0.tar.xz` | `f1a1e398cf4351e9f9949165cb8e5051888762e1c69dc0b0d47deb348d1d7864` | `58cc3fc8c6d6cb2485ab35eb5918e849b5bf1e56522974e106d7a39a88d61dcd` |
| `ngtcp2-1.27.0.tar.xz` | `47a45831928b84f6829834326820b25ecc5728a4971dd1b0cbd7dd4aed99c4d7` | `542dd526d2ea23565f0571cc68df6f05ed11248a90ff0f32de19d8ba589db513` |

Each archive also carries a separate test-framework notice in `tests/munit/COPYING`. nghttp2 additionally contains notices for documentation and mruby components. nghttp3 contains `lib/sfparse/COPYING`; the [WR1200JS provenance artifact](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/53103224811) records `sfparse.c.o` in the HTTP library build metadata, so its notice must be tracked separately from tests and documentation. This establishes archive-level inclusion of that object, with final individual object retention in libcurl still open. None of the 17 board ZIPs from bundle №54 has separately named nghttp2, nghttp3 or ngtcp2 files under `Notices/`. A content comparison of all 204 files under `Notices/` in those ZIPs also found no complete top-level notice or source copyright line from nghttp2, nghttp3, ngtcp2 or sfparse after normalizing whitespace and case. This checks aggregate notice files as well as dedicated filenames. It is scoped to the ZIP notice directories and does not cover material supplied separately.

**sfparse.** The exact `nghttp3-1.20.0/lib/sfparse/COPYING` member identifies MIT terms and sfparse contributors, copyright 2023. Its SHA-256 is `cd6d5feeacf9406fe915d3c23b85a6bf86deecfa1661396b63d2d2188b90beda`. The pinned `lib/nghttp3_http.c` includes the bundled parser header and calls `sfparse_parser_init` and `sfparse_parser_dict` when parsing HTTP fields. Symbol tables from all 42 shipped `libcurl.so.4.8.0` files in bundle №54 expose none of the sfparse, nghttp2, nghttp3 or ngtcp2 names. The remaining image has no such libcurl file. The build references and archive member establish sfparse as a link input. The shipped symbol tables cannot establish individual object retention; the final link map is still needed for that attribution.

**Dropbear ROMFS installation, build #14.** The [successful WR1200JS MIPS run](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/53133236220) at `c4d91672ec00bde568de4e459f79349240168dfe` uploaded `dropbear-link-evidence-license-audit`. The job log records the sequence `cp dropbear-2026.95/dropbearmulti .`, `mipsel-linux-uclibc-strip dropbearmulti`, then `romfs-inst.sh /usr/bin/dropbearmulti`. The artifact compares the original link output with the installed ROMFS executable. The hashes match the prior evidence run. Both ELF reports show entry point `0x4066b0` and 687 dynamic symbols. The ROMFS report has 24 sections compared with 35 in the link output and no static symbol table. The different hashes are consistent with stripping. The artifact has no separate hash of the intermediate stripped copy.

**Final libcurl link.** The [WR1200JS evidence run 53109872593](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/53109872593) succeeded at `345b93b081d46ba1728f9316c4ff1203224e8749` and produced `libcurl-link.map`, SHA-256 `91b193e855fdbac6965870e369516ecfab03d49449f4bb5a121dd4c35a277bd6`. The output memory map has nonempty, nonzero-address code sections from `libnghttp2.a`, `libnghttp3.a`, `libngtcp2.a` and `libngtcp2_crypto_ossl.a`. It also retains code from `libnghttp3.a(sfparse.c.o)`. This confirms that the separate sfparse notice applies to a component retained in the linked WR1200JS library for this run. The map belongs to this evidence build; bundle №54 still has its separately documented version and ROMFS evidence.

The [Stubby recipe](../.internal/firmware/overlay/padavan-4.4/ports/stubby/Makefile) pins getdns 1.7.3 with Stubby 0.4.3. The archive's root `CMakeLists.txt` compiles the JSON and XML parsers into the getdns object target. The Stubby CMake target links getdns and LibYAML. All 40 observed Stubby ELFs have getdns and YAML parser identifiers and list OpenSSL and libc in `DT_NEEDED`. The table records the notice scope for these inputs separately.

| Component | Source evidence within the pinned archive | Scoped SPDX | Output and remaining check |
| --- | --- | --- | --- |
| getdns 1.7.3 | `getdns-1.7.3/LICENSE` | `BSD-3-Clause` | Linked into `/usr/sbin/stubby`; retain the getdns attribution and disclaimer. |
| Stubby 0.4.3 | `getdns-1.7.3/stubby/COPYING` | `BSD-3-Clause` | `/usr/sbin/stubby`; retain the separate Stubby attribution and disclaimer. |
| jsmn | `getdns-1.7.3/src/jsmn/LICENSE` | `MIT` | `src/jsmn/jsmn.c` compiles into getdns objects. Use the final link map to verify retention and preserve the notice in source. |
| yxml | `getdns-1.7.3/src/yxml/COPYING` | `MIT` | `src/yxml/yxml.c` compiles into getdns objects. Use the final link map to verify retention and preserve the notice in source. |
| LibYAML 0.2.5 | `yaml-0.2.5/License` | `MIT` | Target static library linked into Stubby; retain the copyright and permission notice. |
| NTFS-3G 2026.11.30 daemon source | `ntfs-3g-2026.11.30/src/ntfs-3g.c`, `COPYING` | `GPL-2.0-or-later` for the cited translation unit | `/sbin/ntfs-3g` in 32 images; verify exact linkage and retain corresponding source and notices. |
| fuse-lite within NTFS-3G | `ntfs-3g-2026.11.30/libfuse-lite/Makefile.am`, translation-unit headers, `COPYING.LIB` and `COPYING` | Ten C files state `LGPL-2.0-only`; `fusermount.c` refers to GPL and `COPYING` | The internal convenience library builds all eleven C inputs. All 32 packaged NTFS-3G ELFs retain diagnostic strings specific to `fusermount.c`. |

### DNS proxy, USB userspace and NTFS linkage

**USB ModeSwitch.** The [preparation recipe](../tools/prepare-usb-modeswitch.py) verifies both source-lock hashes, stages the C source and header from 2.6.3 and copies only selected 20261111 data rules while preserving existing SDK variants. The archive's `usb_modeswitch.c` identifies 2.6.3 in its header and defines the runtime version as `2.6.2`. All 33 packaged ELFs carry that banner string and list `libusb-1.0.so.0` and `libc.so.0` in `DT_NEEDED`. All nine staged rules match the pinned data archive byte for byte in each of those 33 images. Keep both GPL-2.0-or-later notices and track inherited SDK data separately from the nine verified upstream rules.

The [pinned SDK libusb recipe](https://github.com/vipshmily/padavan-4.4/tree/c25283e915a2a00a763774dd255b14aff997285e/trunk/libs/libusb-1.0) selects `libusb-1.0.27.tar.bz2`, Git blob `9c5f6ba4ccc0411a392ba5c1c404640b8867f491` and SHA-256 `ffaa41d741a8a3bee244ac8e54a72ea05bf2879663c098c82fc5757853441575`. It applies `specifig.patch`, Git blob `eb1e066ddb9258bb18f4921f9996492030005770`, and configures a shared build with udev, examples and tests disabled. Preserve the archive's `COPYING` and the LGPL-2.1-or-later notice in `libusb/core.c` independently of USB ModeSwitch.

All 33 images containing USB ModeSwitch resolve `/lib/libusb-1.0.so.0` to `libusb-1.0.so.0.4.0`. Under QEMU, `libusb_get_version()` returned `1.0.27.11882` in every image. The library bytes have SHA-256 `d3201662dc4f283dc0b457bebe8241a43c38a42dc08f188564afb6956ec9b9ee` in 32 images and `4741cf923d9442b15ebbabbeb525958e65f06a5930bcd47c66060a6fd076d6bc` in one. This verifies version and linkage coverage; byte-identical reproduction across build variants has not been established.

**Mozilla CA bundle.** The [CA provenance record](../.internal/firmware/overlay/padavan-4.4/ports/stubby/ca-bundle-provenance.json) identifies the [curl-distributed PEM conversion dated 2026-09-25](https://curl.se/ca/cacert-2026-09-25.pem), under MPL-2.0. This is target data copied by the two recipes. In bundle №54, each of the 40 Stubby copies at `/usr/share/stubby/ca-certificates.crt` and each of the 40 DoH copies at `/usr/share/doh-proxy/cacert.pem` contained 121 certificates and matched the pinned SHA-256 `a41b5d356aea97a529fe27e0f7316d2f9d946d75927476cf9cf1b90637d00505`. The [repository CA notice](../.internal/firmware/overlay/padavan-4.4/ports/stubby/CA-LICENSE-NOTICE.md) identifies the source and license. No separately named CA or Mozilla notice was found under `Notices/` in the board ZIPs; verify whether another supplied notice covers the data.

- **HTTPS DNS Proxy.** The [workflow](../.github/workflows/build-padavan-4.4-wr1200js.yml) passes `--upstream-candidate` to the [DoH preparation script](../.internal/firmware/overlay/padavan-4.4/ports/doh/integrate-port.py). That selects commit `f654e5577bbb0c8d9d60aced60db193d109b7888` and verifies the archive SHA-256 from the source lock. All 40 packaged daemons carry the corresponding marker. All 40 copies of `/usr/share/doh-proxy/LICENSE` match the preserved MIT notice. ELF metadata confirms dynamic dependencies on c-ares, curl, libev, OpenSSL and zlib.
- **libev 4.33.** The pinned SDK archive `trunk/libs/libev/libev-4.33.tar.gz` matches Git blob `4cb43d84d85258a3610a7c84d3d13afab1450e64` and SHA-256 `507eb7b8d1015fbec5b935f34ebed15bf346bed04a11ab82b8eee848c4205aea`. Its `LICENSE` offers BSD-2-Clause OR GPL-2.0-or-later. The proxy uses its `libev.so.4` interface; record the chosen notice independently of the proxy's MIT notice.
- **eudev.** The [libudev recipe](../.internal/firmware/overlay/padavan-4.4/trunk/libs/libudev/Makefile) verifies the archive SHA-256, disables programs and copies only the shared library and its SONAME link. The 32 observed ELFs depend on libc and the uClibc loader. The archive's `src/libudev/libudev.c` declares LGPL-2.1-or-later, while the top-level `COPYING` contains GPLv2 and `src/libudev/Makefile.am` links shared utility code. Preserve the file-level notices and verify that utility code before assigning a library-wide expression.
- **NTFS-3G.** The [recipe](../.internal/firmware/overlay/padavan-4.4/trunk/user/ntfs-3g/Makefile) configures `--with-fuse=internal` and installs the executable when FUSE is enabled and UFSD is disabled. Upstream `src/Makefile.am` links `libfuse-lite.la` and `libntfs-3g.la`, and the 32 target binaries have no dynamic dependency on either library. Retain the distinct fuse-lite notice and review the exact retained objects and relinking conditions.

The fuse-lite review used the pinned NTFS-3G 2026.11.30 archive, SHA-256 `ef7162b8a94dc1a718d6e1e035345ae5ab96e8fa662b08ffccf06dd46baded43`. The eleven C files listed in `libfuse-lite/Makefile.am` divide as follows:

| Source inputs relative to `libfuse-lite/` | File-level evidence |
| --- | --- |
| `fuse.c`, `fuse_kern_chan.c`, `fuse_loop.c`, `fuse_lowlevel.c`, `fuse_opt.c`, `fuse_session.c`, `fuse_signals.c`, `helper.c`, `mount.c`, `mount_util.c` | Each header states GNU LGPL v2 and refers to `COPYING.LIB`, which contains version 2. |
| `fusermount.c` | The header refers to GNU GPL and `COPYING`, which contains version 2. The header does not explicitly offer later versions. |

The makefile lists `fusermount.c` in the internal library's sources even though the Builder disables installation of a separate mount helper. On the non-Solaris build path, `mount.c` directly calls `fusermount()` for mounting and unmounting. All 32 packaged `ntfs-3g` ELFs retain the same 30 diagnostic literals matched uniquely to `fusermount.c` among the pinned archive's C and header files. This provides positive evidence of retained content from that translation unit. Preserve both notices. Full section membership and relinking evidence remain open.

### Multi-component source archives

**WireGuard and AmneziaWG tools.** Under QEMU, all 41 bundle №54 images containing the VPN manager reported WireGuard tools `v1.0.20210914` and AmneziaWG tools `v3.1.20260812` from their packaged `/usr/libexec/wrvpn/` executables. In each image those two files matched `/usr/bin/wg-standard` and `/usr/bin/awg` byte for byte, respectively. The [profile-manager recipe](../tools/vpn-profiles/Makefile) names the exact archive trees and also compiles selected upstream sources into the separate validators and readback helpers. The kernel modules have distinct source provenance.

**WireGuard and AmneziaWG kernel code.** At the revision used by bundle №54, WireGuard comes from the [pinned SDK kernel tree](https://github.com/vipshmily/padavan-4.4/tree/c25283e915a2a00a763774dd255b14aff997285e/trunk/linux-4.4.x/net/wireguard). The effective kernel configuration included in 38 profiles selects `CONFIG_WIREGUARD=y`, so its output is in the kernel payload. The other three VPN-manager profiles (WR1200JS) do not ship the effective kernel config in this bundle. Both Archer C20 v4 configs omit the enabled WireGuard and AmneziaWG options. No separate `wireguard.ko` was found in the 43 ROMFS inventories.

The [AmneziaWG integration recipe](../.internal/firmware/overlay/padavan-4.4/scripts/add-amneziawg.py) copies the [pinned Nilabsent module subtree](https://github.com/nilabsent/padavan-ng/tree/d2c5846299949c57a4e867284069900b561dd2a4/trunk/linux-3.4.x/net/amneziawg) into the Builder's Linux 4.4 tree and applies its compatibility overlay. The effective configs for the 38 profiles above select `CONFIG_AMNEZIAWG=m`. Direct SquashFS inventories confirm `/lib/modules/4.4.302/kernel/net/amneziawg/amneziawg.ko` in 41 profiles, including all three WR1200JS profiles, and its absence in both Archer C20 v4 profiles.

Both pinned kernel entry points declare SPDX `GPL-2.0` and carry Jason A. Donenfeld's copyright notice. The AmneziaWG entry point additionally carries AmneziaVPN's notice. A complete scan of the two pinned source subtrees matched every downloaded file against its Git blob ID. The table records the literal source labels. The counts cover source trees, including architecture-specific code, build inputs and tests.

| Source label | WireGuard tree `87db3bc622c2026b55f6e7b0f72b7a44a094bbe3` | AmneziaWG donor tree `b21a61370c52a0dabb5037e648dd77d75ebe386a` |
| --- | ---: | ---: |
| `GPL-2.0` | 39 | 44 |
| `GPL-2.0-or-later` | 1 | 1 |
| `GPL-2.0 OR MIT` | 35 | 35 |
| `GPL-2.0 OR BSD-3-Clause` | 7 | 7 |
| `(GPL-2.0 WITH Linux-syscall-note) OR MIT` | 1 | 1 |
| No explicit SPDX tag | 14 | 49 |
| **Total** | **97** | **137** |

The GPL-or-MIT labels occur in Zinc sources and headers. The GPL-or-BSD labels occur in assembly-generator scripts. The syscall note is on `uapi/wireguard.h` in both trees. The AmneziaWG integration replaces three files from the donor: the Builder's `compat/compat.h` declares `GPL-2.0`, its `compat/crypto/chacha/include/crypto/chacha.h` declares `GPL-2.0 OR MIT`, and its `Kconfig` has no explicit SPDX tag. The source inventory does not establish which compatibility objects were linked for each target or whether distributed notices cover them.

A review of all 63 entries without SPDX tags found explicit prose grants in nine source-tree entries, counting copies separately.

| File relative to the source subtree | Trees | Grant and copyright notice |
| --- | --- | --- |
| `compat/dst_cache/dst_cache.c` | Both | GPL-2.0-or-later. Paolo Abeni, 2016. |
| `compat/memneq/memneq.c` | Both | GPL-2.0-only or BSD-3-Clause. OpenVPN Technologies, Inc., 2013. The BSD alternative requires preserving the notice, conditions and disclaimer in source or reproducing them in materials accompanying binary distribution. |
| `compat/siphash/include/linux/siphash.h`, `compat/siphash/siphash.c` | Both | The headers state dual BSD/GPLv2. Jason A. Donenfeld, 2015–2019. The headers do not specify a BSD variant. |
| `compat/ip_tunnel/ip_tunnel.c` | AmneziaWG donor | GPL-2.0-only. Nicira, Inc., 2013. |

The remaining 54 entries had no explicit grant identified by the file-level scan. They include compatibility headers, build and test metadata, and the AmneziaWG-specific `header_protection` and `junk` sources and headers.

The donor commit [`5b47df886bd9`](https://github.com/nilabsent/padavan-ng/commit/5b47df886bd9d6599a7361c1ae741f831394d850) identifies AmneziaWG upstream tag [`v3.1.20260828`](https://github.com/amnezia-vpn/amneziawg-linux-kernel-module/tree/3c38e168beb7c60dec41dfe423d41555205a3dac). Comparing the complete upstream `src/` inventory with the pinned donor subtree by relative path and Git blob ID yields 112 identical files, 20 modified files and five additional donor files. In particular, `header_protection.h`, `junk.c` and `junk.h` are byte-identical to upstream. The donor's `header_protection.c` differs. Upstream [`COPYING`](https://github.com/amnezia-vpn/amneziawg-linux-kernel-module/blob/3c38e168beb7c60dec41dfe423d41555205a3dac/COPYING) contains GPLv2 and is outside `src/`, so the Builder's donor-subtree copy does not carry that file into the prepared module tree. Keep upstream COPYING with source and notice reconciliation, preserve file-specific grants, and review donor modifications and additions separately before treating the license mapping as complete.

The pinned WireGuard and AmneziaWG archives contain the same GPLv2 `COPYING` text. Both also contain MIT-licensed platform headers and `netlink.h` under LGPL-2.1-or-later. The WireGuard main translation unit states GPLv2; the AmneziaWG fork's main translation unit offers GPLv2 or MIT. Keep the per-file grants and notices in the component inventory. The workflow's separate `evidence_only` step exports the two COPYING files for audit. No independently named WireGuard or AmneziaWG notice was found under `Notices/` or the inspected ROMFS license directories in bundle №54.

**Privoxy 4.2.0.** The [target recipe](../.internal/firmware/overlay/padavan-4.4/ports/privoxy/Makefile) verifies the archive SHA-256 `6f91267f81f626c416994db89ab62f4d09246eebf4754b81186e13a18ee9028f`. Its target installs the daemon, templates and configuration data. All 41 daemon ELFs list `libz.so.1`, `libpcre2-8.so.0`, `libpcre2-posix.so.3` and `libc.so.0` in `DT_NEEDED`. In each image the sampled `/usr/share/privoxy/templates/blocked` file is byte-identical to the pinned archive copy. The recipe compacts and adjusts the default configuration, so the template comparison does not imply that the configuration is unchanged.

| Privoxy component | Scoped license evidence | Builder role |
| --- | --- | --- |
| Main daemon | `jcc.c` declares GPL-2.0-or-later; preserve root `LICENSE` and applicable upstream notices | Compiled into `/usr/sbin/privoxy`. |
| Templates and configuration | The sampled template refers to the upstream manual's copyright and license; the source archive retains `LICENSE` and `LICENSE.GPLv3` | Shipped data under `/usr/share/privoxy/`. Verify the notice scope per asset before assigning a common expression. |
| docbook2man | `utils/docbook2man/docbook2man-spec.pl` declares GPL-2.0-or-later and has separate `COPYING` | Upstream uses it in the man-page generation rule. The firmware runs the default program/action target and does not install this Perl utility. |

The pinned **eudev** archive (`9e7c4e744b9e7813af9acee64b5e8549ea1fbaa3`) contains 34 C inputs across the `libudev_la_SOURCES` and `libudev_shared_la_SOURCES` lists. The eight public libudev translation units and 24 shared utility translation units state `LGPL-2.1-or-later` in their headers. The two remaining compiled inputs have distinct notices:

| eudev source input | File-level notice | Build attribution |
| --- | --- | --- |
| `src/shared/MurmurHash2.c` | Public-domain dedication by Austin Appleby; preserve the statement | Listed in the shared convenience library linked into libudev. |
| `src/shared/siphash24.c` | Public-domain dedication with explicit reference to CC0 1.0; preserve the notice | Listed in the same convenience library. |

Archive inspection found the top-level GPLv2 `COPYING` as its sole standalone license file. Preserve the full LGPL 2.1 text and the two separate source notices in redistribution materials. The 34 sources are build inputs. The exact sections selected by the final linker, and the notice scope of included headers, remain open. No archive-wide or binary-wide SPDX expression is assigned.

The per-image reports from bundle №54 verify Dropbear 2026.95 in all 43 profiles and OpenSSL 3.5.10 in the 42 profiles that enable it. The [Dropbear preparation script](../.internal/firmware/overlay/padavan-4.4/ports/ssh/prepare-dropbear.py) verifies the archive SHA-256 before staging it. The ZeroTier recipe pins the whole source archive and explicitly disables the nonfree controller, SSO and full OpenTelemetry build. The pinned upstream makefile still selects several components from `ext/`.

**Dropbear archive notice verification (2026-12-31).** [CI run 53036345036](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/53036345036) succeeded against commit `8076a5bf7d6c836d1c58e209f147d62333d04c65`. Both repository archives (2024.85 and 2026.95) matched their locked SHA-256 and byte sizes; all six declared license files were read directly from the archives. The actual notices confirm permissive terms: Dropbear and PuTTY-derived key import (MIT), OpenSSH 3.5p1 `sshpty.c` (custom permissive terms requiring clear marking of derived versions and naming restrictions for protocol-incompatible derivatives), OpenSSH 3.6.1p2 listed files (BSD-2-Clause), TweetNaCl 20140427-derived code (public-domain dedication), LibTomCrypt (public-domain dedication or WTFPL-2.0), and LibTomMath (Unlicense). No prohibition on redistribution was found in the inspected notices, subject to their applicable conditions. Preserve the complete compound root notice and both library notices. **Debian packaging template verification:** [CI run 53036829785](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/53036829785) succeeded against commit `fb80a15eca179c38ea363627a0f44e23347fe470`. Both archives contain byte-identical `debian/copyright.in` files (SHA-256 `4e9d0f1a5307c753ef372cdd6b2f52fdd3df909ac2e13dc0ab800c11c0bb996c`). The template records Debian packaging history, upstream origin and authorship; its Copyright section is empty. No additional restriction or conflict with the inspected notices was found in this template. It does not replace the actual license notices. This is not clearance of the entire archive or binary release: other file-level terms, final linked-object coverage and release notice delivery remain to be checked. Both lock entries remain `partial`.


| Component | Scoped notice in the source archive | Build or firmware attribution |
| --- | --- | --- |
| OpenSSL 3.5.10 | `LICENSE.txt`, Apache-2.0 | Target `libssl.so.3` and `libcrypto.so.3`; preserve applicable upstream and third-party notices. |
| Text-Template 1.56 | `external/perl/Text-Template-1.56/LICENSE`, GPL-1.0-or-later OR Artistic-1.0-Perl | Bundled Perl build helper. No standalone module was observed in the inspected ROMFS trees. Preserve its separate notice when distributing the source archive. |
| Dropbear and imported source | Root `LICENSE` includes the Dropbear MIT terms and separate notices for OpenSSH, PuTTY and TweetNaCl-derived code | `/usr/bin/dropbearmulti`; upstream `Makefile.in` assembles selected applet objects and links the LibTom dependencies. Preserve the entire compound notice, including the key conversion attribution. |
| LibTomCrypt | `libtomcrypt/LICENSE`, public-domain dedication or WTFPL-2.0 as stated by the archive | The upstream makefile names the bundled static archive `libtomcrypt/libtomcrypt.a`. Confirm individual objects against the final link map. |
| LibTomMath | `libtommath/LICENSE`, Unlicense | The upstream makefile names the bundled static archive `libtommath/libtommath.a`. Preserve the exact notice and confirm individual objects against the final link map. |
| ZeroTier 1.16.2 core | `LICENSE-MPL.txt`, MPL-2.0 in the scope described by `LICENSE.txt` | `/usr/bin/zerotier-one` in 40 images. Preserve the applicable file-level source and notices. |
| ZeroTier bundled MiniUPnPc | `ext/miniupnpc/LICENSE`, BSD-3-Clause | The [Builder recipe](../.internal/firmware/overlay/padavan-4.4/ports/zerotier/Makefile) selects the bundled object list with `MINIUPNPC_IS_NEW_ENOUGH=0`. |
| ZeroTier bundled libnatpmp | `ext/libnatpmp/LICENSE`, BSD-3-Clause | The [source preparation script](../tools/prepare-zerotier-source.py) replaces the host-header test with an unconditional selection of the bundled target objects. None of the 40 packaged ZeroTier ELFs has a dynamic libnatpmp dependency. |
| ZeroTier bundled http-parser | `ext/http-parser/LICENSE-MIT` and the file-level notices | The upstream makefile includes `ext/http-parser/http_parser.o` in the daemon's objects. Preserve its distinct attribution. |
| ZeroTier nonfree source | Upstream umbrella notice points to `nonfree/LICENSE.md` | The Builder recipe passes `ZT_NONFREE=0` and `ZT_CONTROLLER=0`. Upstream includes `objects-nonfree.mk` only with `ZT_NONFREE=1`. This distinguishes the target build from the scope of the preserved source archive. |

All 40 packaged ZeroTier ELFs list `libatomic.so.1`, `libgcc_s.so.1`, `libc.so.0` and `ld-uClibc.so.1` in `DT_NEEDED`. The Builder requests static libstdc++, and the binaries carry C++ runtime identifiers without a dynamic libstdc++ dependency. The archive also contains inja 3.3 and nlohmann JSON with separate MIT notices (`ext/inja/LICENSE` and `ext/nlohmann/LICENSE.MIT`). The preparation script adapts inja for the target C library. Final object membership and header attribution, including the OpenTelemetry API-only include path, remain open.

### Zapret2 and dependencies recorded outside the source lock

The 12 entries in the WR1200JS nested-archive manifest already join to the main source lock by archive SHA-256. Zapret2 is separate. Its [source snapshot manifest](../.internal/firmware/third_party/bol-van/zapret2-source-manifest.json) records upstream commit `7ed891086e276c9b749825d4d4b4d4e23180a593`, the original archive SHA-256 and the per-file hashes, including the local Lua compatibility change. Its three Netfilter inputs are pinned by the [Netfilter manifest](../.internal/firmware/third_party/netfilter/SOURCE-MANIFEST.json).

All 43 bundle №54 images contain `/usr/sbin/nfqws2`. Each binary embeds that source commit, and every ELF lists only `libc.so.0` in `DT_NEEDED`. The [target build recipe](../tools/zapret2/build-nfqws2.sh) compiles the three Netfilter libraries and the SDK's zlib and Lua sources into the executable. The three installed Zapret2 Lua scripts and `/usr/share/licenses/zapret2/LICENSE.txt` also match the tracked snapshot byte for byte in all 43 images.

Here №54 is the [shared GitHub Actions run number](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/52954617642). The published [WR1200JS firmware build #59](https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/wr1200js-classic-build59) is a separate package from source revision `c3764a41e0fd1bdab30f5d6b3cc196445836604c`. Its ZIP SHA-256 is `768cf0b4b7c71fbb8f02e70a938708af5ca7b443b8ed31c23e08c512df599548`. Separate extraction of the Standard, SQM and IoT TRX from that ZIP confirmed the same `nfqws2` source revision `7ed891086e276c9b749825d4d4b4d4e23180a593` and the same SHA-256 for `zapret-lib.lua` in all three profiles.

All three build #59 TRX contain an identical `/usr/sbin/nfqws2` (SHA-256 `e8150ff754b918477e74b2864db68c820b7f38a9e3b501a9891bd14bcc52d113`). Each ELF lists only `libc.so.0` in `DT_NEEDED`. All three ROMFS copies of `/usr/share/licenses/zapret2/LICENSE.txt` have SHA-256 `d089978dd77d53cb6aa5dff51cfdbff617e52dd44af1ac44a6df02c6644f17d5`. The release ZIP has 14 files under `Notices/`. None is dedicated to libmnl, libnfnetlink, libnetfilter_queue, Lua or zlib. The combined component notice has no entries naming those inputs, and the ROMFS license paths contain no separately named notices for them. The notice gap therefore applies to the downloaded build #59 package as well as to the separately inspected CI bundle №54.

| Component | Pinned source and notice | Firmware output or role |
| --- | --- | --- |
| Zapret2 core | Vendored snapshot and `docs/LICENSE.txt` (MIT for upstream core); preserve the separate notices carried by imported files | `/usr/sbin/nfqws2` and three Lua modules under `/usr/share/zapret2/` |
| libmnl 1.0.5 | `libmnl-1.0.5.tar.bz2`, `COPYING` inside the archive; recorded as LGPL-2.1-or-later | Compiled into `nfqws2`; retain applicable notice, source and relinking evidence |
| libnfnetlink 1.0.2 | `libnfnetlink-1.0.2.tar.bz2`, `COPYING` inside the archive; `src/libnfnetlink.c` specifies GPL-2.0-only, and `src/iftable.c` and `src/rtnl.c` specify GPL-2.0-or-later | Compiled into `nfqws2`; retain applicable notice and corresponding source |
| libnetfilter_queue 1.0.5 | `libnetfilter_queue-1.0.5.tar.bz2`, `COPYING` inside the archive; recorded as GPL-2.0-or-later | Compiled into `nfqws2`; retain applicable notice and corresponding source |
| Lua 5.1.5 | Pinned SDK path `trunk/user/lua51/lua-5.1.5/`; `COPYRIGHT` (MIT), Git blob `a86026803a033ebeeeca701493a1f8ef51c8e905` | Library sources compile into `nfqws2`; the recipe excludes the standalone interpreter and compiler translation units |
| zlib 1.3.1 | Pinned SDK path `trunk/libs/libz/zlib-1.3.1.tar.gz`, SHA-256 `9a93b2b7dfdac77ceba5a558a580e74667dd6fede4585b91eefb60f03b72df23`; `zlib-1.3.1/LICENSE` (Zlib) | Library sources compile into `nfqws2`; audit any separately installed zlib library independently |

The three bundled archives consumed by the recipe are tracked under [the Netfilter input directory](../.internal/firmware/third_party/netfilter/). Direct comparison against the Git trees for build #59 and bundle №54 confirms identical archives in both revisions. Hashes below are SHA-256 values of the full archives and the exact extracted notices.

| Archive | Archive SHA-256 | Notice member | Notice SHA-256 |
| --- | --- | --- | --- |
| `libmnl-1.0.5.tar.bz2` | `274b9b919ef3152bfb3da3a13c950dd60d6e2bcd54230ffeca298d03b40d0525` | `libmnl-1.0.5/COPYING` | `dc626520dcd53a22f727af3ee42c770e56c97a64fe3adb063799d8ab032fe551` |
| `libnetfilter_queue-1.0.5.tar.bz2` | `f9ff3c11305d6e03d81405957bdc11aea18e0d315c3e3f48da53a24ba251b9f5` | `libnetfilter_queue-1.0.5/COPYING` | `91df39d1816bfb17a4dda2d3d2c83b1f6f2d38d53e53e41e8f97ad5ac46a0cad` |
| `libnfnetlink-1.0.2.tar.bz2` | `b064c7c3d426efb4786e60a8e6859b82ee2f2c5e49ffeea640cfe4fe33cbc376` | `libnfnetlink-1.0.2/COPYING` | `91df39d1816bfb17a4dda2d3d2c83b1f6f2d38d53e53e41e8f97ad5ac46a0cad` |

The recipe compiles all nine Netfilter `src/*.c` translation units. The four libmnl units explicitly grant LGPL-2.1-or-later. Both libnetfilter_queue units grant GPL-2.0-or-later. The three libnfnetlink units have the mixed grants listed above and recorded in the [source manifest](../.internal/firmware/third_party/netfilter/SOURCE-MANIFEST.json). In particular, the later-version permission in two libnfnetlink files does not extend to `src/libnfnetlink.c`. These findings are scoped to the compiled C files. Included headers and other linked inputs still require their own review before assigning terms to the finished executable.

The Netfilter include chain also carries separate evidence. Zapret2's `darkmagic.c` includes the vendored `libmnl/libmnl.h`, which has no file-level license statement. Its `nfqws.c` includes `libnetfilter_queue/libnetfilter_queue.h`. That header records Harald Welte's 2005 copyright and incorporates the GNU GPL by reference without naming a version. It includes `libnfnetlink/libnfnetlink.h`, which records Welte's 2002 copyright without a license statement, and the untagged `libnetfilter_queue/linux_nfnetlink_queue.h`. The Netfilter translation units also reference Linux interface headers. The recipe searches libmnl's include directory before the other Netfilter archives, so its bundled `linux/netlink.h` is a candidate for those includes. Preserve the archive notices and header attributions together. Exact resolution of Linux interface headers and conditional includes requires compiler dependency output from the target build.

The [Zapret2 candidate workflow](../.github/workflows/zapret2-candidate.yml) collects the SSP target compiler's header trace and checks that it includes the vendored libmnl header. Its standalone MIPS flags provide candidate evidence. The [WR1200JS evidence-only build](../.github/workflows/build-padavan-4.4-wr1200js.yml) records a separate trace under the firmware recipe's own flags, which is the appropriate evidence for firmware-specific header resolution.

[Candidate run 53058415976](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/53058415976) succeeded at `83b440f03f1f03a4e81bd5965cec19021f2d3174`. Its `nfqws2-headers.log` SHA-256 is `5999fe4592f8f29615b5e7e84c24d09e9dfdda1092860c24cd6d29ba45d7e672`. The output is a 669,224-byte MIPS ELF with `libc.so.0` as its sole `DT_NEEDED` entry. The trace resolves these headers to the extracted, pinned archives:

| Archive | Header paths under `include/` |
| --- | --- |
| libmnl 1.0.5 | `libmnl/libmnl.h`, `linux/netlink.h`, `linux/socket.h` |
| libnetfilter_queue 1.0.5 | `libnetfilter_queue/libnetfilter_queue.h`, `libnetfilter_queue/linux_nfnetlink_queue.h`, `linux/netfilter/nfnetlink_queue.h` |
| libnfnetlink 1.0.2 | `libnfnetlink/libnfnetlink.h`, `libnfnetlink/linux_nfnetlink.h`, `libnfnetlink/linux_nfnetlink_compat.h`, `linux_list.h` |

The trace also confirms the generated `compat/sys/capability.h` shim and eleven headers from zlib 1.3.1. In particular, `linux/netlink.h` and `linux/socket.h` resolve to the libmnl archive in this candidate. This is target-compiler evidence for the standalone candidate. The firmware-mode trace below records a different include resolution for four paths.

[WR1200JS firmware evidence run 53103224811](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/53103224811) succeeded at `b542d63c5a2936880fac595134763b01c6d5d53a`. The built Linux 4.4.302 TRX has SHA-256 `482acf6607e8f0fc15faaa08875d2668aa0dca1633f37bc5cd93185a708b1e34`. The verification artifact's `nfqws2-headers.log` has SHA-256 `e0dc8af42f2affd786576cb8c3b94c31d95e5b8cb5882455619a72028b795585`. It shows the compiler resolving `libmnl/libmnl.h` and the three `libnfnetlink/*.h` paths listed above from `trunk/stage/include/`. The other six Netfilter header paths, eleven zlib headers and the generated capability shim still resolve inside the recipe's temporary directory. The pinned SDK's [libmnl recipe](https://github.com/vipshmily/padavan-4.4/blob/c25283e915a2a00a763774dd255b14aff997285e/trunk/libs/libmnl/Makefile) and [libnfnetlink recipe](https://github.com/vipshmily/padavan-4.4/blob/c25283e915a2a00a763774dd255b14aff997285e/trunk/libs/libnfnetlink/Makefile) install headers under the staging prefix. The SDK archives and the Builder's vendored archives have identical Git blob IDs: `3703a4deef97bb566166655f8328759e476466fb` for libmnl and `a804c02aa9a37d6580e3d51193308e8f91fe4dc0` for libnfnetlink. The SDK libmnl patch changes only `Makefile.am` and `configure.ac`; the libnfnetlink recipe applies no source patch. The trace and recipes therefore identify the source archives for the staged copies. The run did not retain the staged files themselves for byte-level comparison.

The same run's Dropbear link map (SHA-256 `acfa6cec5c0cc3afba5920e5ee5d536440b47431d81c31204ddaa9892aac5fff`) shows objects selected from both `libtomcrypt.a` and `libtommath.a`. The separately inspected ROMFS `/usr/bin/dropbearmulti` is MIPS and declares `libz.so.1` and `libc.so.0` as dynamic dependencies. Its SHA-256 (`f4abbc866532ac66acdf0223b86887a2badada270d68cd4ff87fe0152b9f466f`) differs from the pre-install executable's (`01d51044fac75b2ba3bb99ce75c2718179572dca4b49d0d57cc8aa81c7e14e71`). The artifacts establish the build link and the packaged ELF separately. The [pinned SDK install recipe](https://github.com/vipshmily/padavan-4.4/blob/c25283e915a2a00a763774dd255b14aff997285e/trunk/user/dropbear/Makefile) copies and strips the executable before ROMFS installation. The Builder preparation replaces the release and firmware patch while preserving those commands. The ELF reports show the same entry point and 687 dynamic symbols, while the section count falls from 35 to 24 and the 1,374-entry static symbol table disappears. This is consistent with the recipe's strip step. A byte-for-byte reproduction of the post-strip file was not performed.

The inspected profile images carry the Zapret2 core notice. No separately named Netfilter, Lua or zlib notices were found under the image license paths or the board ZIPs' `Notices/` directories. This is a package-evidence gap. Verify whether another supplied notice covers each incorporated component and review the combined executable's licensing and corresponding-source obligations before any redistribution decision.

## Deeper review: active SSP toolchain and kernel/userspace

The active release is [toolchain-source-ssp-v1](https://github.com/Andrzej1973/padavan-classic-builder/releases/tag/toolchain-source-ssp-v1), built from generator revision `b029270fd2c2e0eb00b770d34b4237ab76037cc4` (source run [50747389422](https://github.com/Andrzej1973/padavan-classic-builder/actions/runs/50747389422)). The pinned build log identifies these downloaded source packages:

- crosstool-NG 1.26.0; GCC 10.5.0; binutils 2.40; GDB 13.2;
- uClibc-ng 1.0.48; Linux 4.4.198 source/header input;
- GMP 6.2.1, MPFR 4.2.1, MPC 1.2.1, Expat 2.5.0 and ncurses 6.4.

The release publishes three separately hashed artifacts: the compiler candidate (`96aef96e…`, 28,502,524 bytes), the build-source bundle (`aa61d924…`, 110,257,280 bytes) and the package-source bundle (`e5ae36a8…`, 135,189,936 bytes). The source bundles contain the exact generator/libc/kernel input and fetched package tarballs. The build log says crosstool-NG collected license files into `out/share/licenses`. This is meaningful preservation evidence, but it does not yet prove that each installed file or firmware-bundled runtime component is mapped to the correct notice.

Component-level evidence currently confirms:
- uClibc-ng 1.0.48 is declared `LGPL-2.1+` by exact-version Buildroot package metadata;
- GCC 10.5.0 is packaged as `GPL-3.0-or-later WITH GCC-exception-3.1`;
- MPFR 4.2.1 is `LGPL-3.0-or-later`;
- Expat 2.5.0 uses the MIT/X Consortium license;
- binutils 2.40 and ncurses 6.4 contain more than one notice/license scope in their source trees.

#### Verified SSP runtime in the firmware

The three downloaded release archives match the SHA-256 values in the source lock. For bundle №54, each of the four runtime ELF files below was byte-identical across all 43 images after extracting it from SquashFS. Applying the candidate's own `mipsel-linux-uclibc-strip --strip-all` to the corresponding `mipsel-linux-uclibc/sysroot/lib/` input reproduced the packaged bytes. The same result was observed with `--strip-unneeded`, so this comparison identifies the inputs without distinguishing which equivalent flag the build used.

| Runtime file in all 43 images | Source component | ROMFS SHA-256 |
| --- | --- | --- |
| `/lib/ld-uClibc-1.0.48.so` | uClibc-ng 1.0.48 loader | `971bfa8b7321c731bb02cdc803ab5cd94823de891a5c7031c2d39311fe41d7f4` |
| `/lib/libuClibc-1.0.48.so` | uClibc-ng 1.0.48 libc | `6af88068dd196c5c10f3672a860048c6f0d8220367128ae45b52c49418df8409` |
| `/lib/libthread_db-1.0.48.so` | uClibc-ng 1.0.48 thread debugging library | `f76c69ef723d392bfb42ab11300abeabe533c06d7998775805aba8ad83d18957` |
| `/lib/libgcc_s.so.1` | GCC 10.5.0 target runtime | `44f3cc65759439bdc80530665dad0c86a6d84a3350376120f019f6b00f58adc2` |

The compiler asset preserves `share/licenses/uClibc-ng/COPYING.LIB` and `COPYING.LIB.boilerplate`, and the build-source asset holds the exact `uClibc-ng-1.0.48.tar.xz` (SHA-256 `3bf5fc6cc5cbc454b6c478424755c6f71e7c15578a2c966f02606aa5c5596e21`). The GCC notices include `share/licenses/gcc/COPYING3` and `COPYING.RUNTIME`. Review LGPL source and relinking conditions for the uClibc-ng files, and preserve the GCC Runtime Library Exception with the applicable target runtime notices.

The toolchain file `mipsel-linux-uclibc/sysroot/lib/libatomic.so.1.2.0` is installed as `/lib/libatomic.so.1` in 42 images. Two copies match the original SHA-256 `70aa30b86892320214f087f0ca0793c5d7918d5efa149e3654ac9c1fd9ed9aa9`. The other 40 match SHA-256 `f2e4c8f7352494e51814da42f311b8504648463a875f996fd8f66e4ceaaebfb8`, reproduced using the pinned toolchain's `strip --strip-all -R .comment`. The standalone `libstdc++.so.6.0.28` filename was absent. Its static inclusion in ZeroTier is tracked separately above.

The compiler asset also contains the host executables `bin/mipsel-linux-uclibc-gcc`, `bin/mipsel-linux-uclibc-ld.bfd` and `bin/mipsel-linux-uclibc-gdb`. These map to GCC, binutils and GDB in the separately distributed toolchain. crosstool-NG is the generator (`ctng.tar.xz`, SHA-256 `e8ce69c5c8ca8d904e6923ccf86c53576761b9cf219e2e69235b139c8e1b74fc`). The build's Linux 4.4.198 tree is the source of toolchain headers; the firmware images in this audit use Linux 4.4.302. GMP, MPC, MPFR, Expat and ncurses notices are present under their respective directories in `share/licenses/`. Notice presence alone leaves individual host linkage and mixed source scopes in binutils, GCC, GDB and ncurses open. The active toolchain inventory remains `partial`.

#### Nested toolchain package sources

These are the hashes of the member archives inside `toolchain-package-sources.tar.xz`. Notice names are relative to the installed toolchain's `share/licenses/`.

| Nested source archive | SHA-256 | Retained notices |
| --- | --- | --- |
| `binutils-2.40.tar.xz` | `0f8a4c272d7f17f369ded10a4aca28b8e304828e95526da482b0ccc4dfc9d8e1` | binutils/COPYING, COPYING.LIB, COPYING3, COPYING3.LIB and subtree notices |
| `expat-2.5.0.tar.xz` | `ef2420f0232c087801abf705e89ae65f6257df6b7931d37846a193ef2e8cdcbe` | expat/COPYING |
| `gcc-10.5.0.tar.xz` | `25109543fdf46f397c347b5d8b7a2c7e5694a5a51cce4b9c6e1ea8a71ca307c1` | gcc/COPYING3, COPYING.RUNTIME and subtree notices |
| `gdb-13.2.tar.xz` | `fd5bebb7be1833abdb6e023c2f498a354498281df9d05523d8915babeb893f0a` | gdb/COPYING, COPYING.LIB, COPYING3, COPYING3.LIB and subtree notices |
| `gmp-6.2.1.tar.xz` | `fd4829912cddd12f84181c3451cc752be224643e87fac497b69edddadc49b4f2` | gmp/COPYING, COPYING.LESSERv3, COPYINGv2, COPYINGv3 |
| `mpc-1.2.1.tar.gz` | `17503d2c395dfcf106b622dc142683c1199431d095367c6aacba6eec30340459` | mpc/COPYING.LESSER |
| `mpfr-4.2.1.tar.xz` | `277807353a6726978996945af13e52829e3abd7a9a5b7fb2793894e18f1fcbb2` | mpfr/COPYING, COPYING.LESSER |
| `ncurses-6.4.tar.gz` | `6931283d9ac87c5073f30b6290c4c75f21632bb4fc3603ac8100812bed248159` | ncurses/COPYING |

### Kernel and userspace boundary

The firmware kernel is built from the pinned SDK tree and the [Builder's Linux 4.4.302 update](../.internal/firmware/overlay/padavan-4.4/ports/linux-4.4.302/README.md). Upstream stable tag [v4.4.302](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/tag/?h=v4.4.302) resolves to `a09b2d8f61ea0e9ae735c400399b97966a9418d6`. The inputs include the SDK tree at `c25283e915a2a00a763774dd255b14aff997285e` and the Builder patch `ports/linux-4.4.302/update.patch.xz`, SHA-256 `5fecf2ff6d86c4b1f1fb5f0f8b47b645ee0897c3e0af792ea07d26f9933d4163`. The [preparation script](../tools/prepare-linux-4.4.302.py) checks that hash and the kernel release before and after applying the patch. Per-board additions and effective configs are also necessary to reproduce the delivered kernel and modules.

All 43 checksum-verified bundle №54 images place their `.ko` files under `/lib/modules/4.4.302/`. One module was extracted per image to verify embedded vermagic. All report Linux 4.4.302 for 32-bit MIPS32r2, with SMP in 30 images and without SMP in 13. Module-directory and vermagic checks establish the packaged kernel interface version. They leave per-module source notices and built-in object attribution open.

The exact Padavan revision `c25283e915a2a00a763774dd255b14aff997285e` contains `trunk/linux-4.4.x/COPYING`, which states GPL version 2 only as the Linux kernel baseline. The same Padavan source record also spans userspace, libraries, tools, firmware and vendor additions. Individual kernel files and UAPI headers can have specific compatible licenses/exceptions. The correct result is a **partial tree-level inventory**, not a whole-tree `GPL-2.0-only` claim. A release-grade manifest still needs to separate the configured kernel build closure, target userspace packages and non-built source baggage.

### Excluded source scope

The donor exclusion is a license-review disposition. Bundle №54 contains outputs associated with both donor records.

| Radio | Source-to-output evidence | Profiles in bundle №54 |
| --- | --- | --- |
| RT2860v2 (MT7620 2.4 GHz) | The [preparation workflow](../.github/workflows/build-padavan-4.4-wr1200js.yml) pins the shared donor at `d2c5846299949c57a4e867284069900b561dd2a4`. The [MT7620 staging recipe](../tools/mt7620/stage.py) copies the RT2860v2 subtree and verifies patch and additional file hashes before installing it into the target kernel tree. All eight packaged kernel configurations have `CONFIG_RT2860V2_AP=y`, selecting the driver as built-in. | Standard and SQM on Mi Mini, Newifi Mini, Mi Router 3 SPI and Mi Router 3 NAND |
| MT7628 AP (2.4 GHz) | The [MT7628 staging recipe](../tools/mt7628/stage.py) verifies the donor commit `d2e524049fa4c41f5c445d17eefc1d27ce65c6a1` and the separate `mt7628` and `mt7628_ap` Git tree IDs. All four effective kernel configurations contain `CONFIG_MT7628_AP=m`; each packaged SquashFS contains `mt7628_ap.ko`. | Mi Router 4C Standard and SQM; Archer C20 v4 Standard and Performance |

The 5 GHz modules are distinct outputs. MT7620 images above contain `mt76x2_ap.ko`; Archer C20 v4 contains `mt7610_ap.ko`, which the MT7628 recipe stages separately through the [SNR radio preparation](../tools/prepare-snr-me1-radio.py). These modules need their own component-level notice review. The rows establish recipe, effective configuration and packaged-output evidence. OEM binary equivalence and physical operation remain unverified.

The two pinned radio donor snapshots are excluded from this active SPDX review because their inspected vendor source headers explicitly describe unpublished/confidential trade-secret material and require prior written consent for alteration. No public redistribution license or written permission was verified here. The records remain **not cleared**; exclusion does not mean the code is redistributable. Three superseded toolchain registrations have been removed from the current source lock because firmware workflows now consume the owned SSP release. Their historical checksum/build evidence remains under `docs/evidence/`; it is not a current build input or redistribution approval. The candidate-builder recipe (`.internal/firmware/toolchains/wr1200js/crosstool.config` and `sources.json`) is intentionally retained because `tools/toolchain/build.sh` copies both files when generating future SSP candidates. This cleanup removes stale inventory rows only: it does not delete historical remote release assets or Actions run evidence.

### Base userspace components confirmed in firmware

| Component | ROMFS and link evidence from bundle №54 | Notice scope |
| --- | --- | --- |
| NDisc6 1.0.8 | `/usr/bin/ndisc6` and `/usr/bin/rdisc6` appear together in 41 profiles and carry version 1.0.8. Both require only `libc.so.0`. The [recipe](../.internal/firmware/overlay/padavan-4.4/trunk/user/ndisc6/Makefile) installs those two outputs. The upstream build compiles both from `src/ndisc.c` with different options and builds other utilities separately. | Package README and `COPYING` document the GPLv2 baseline. The compiled `src/ndisc.c` advertises specifically GPL-2.0-only OR GPL-3.0-only. Preserve the file-level notices and corresponding source. |
| libqrencode 4.1.1 | `/usr/bin/qrencode` appears in 41 profiles, identifies 4.1.1 and requires only `libc.so.0`. The [recipe](../.internal/firmware/overlay/padavan-4.4/trunk/libs/libqrencode/Makefile) pins the release commit and builds the library statically, with PNG disabled. | LGPL-2.1-or-later appears in `qrenc.c`; preserve `COPYING` and verify corresponding-source and relinking materials for the statically linked executable. |
| dosfstools 4.2 | `/sbin/dosfsck` appears in 32 profiles, identifies 4.2 and requires `libiconv.so.2` and `libc.so.0`. The packaged libiconv is verified below. | `src/fsck.fat.c` states GPL-3.0-or-later; preserve `COPYING` and the corresponding source. |

No separately named notice for these three projects was found under `Notices/` in the board ZIPs.

**GNU libiconv 1.17.** The [pinned SDK recipe](https://github.com/vipshmily/padavan-4.4/tree/c25283e915a2a00a763774dd255b14aff997285e/trunk/libs/libiconv) uses `libiconv-1.17.tar.gz` (Git blob `12b0cd736a0d3cea94242137e67262c0e1f57e51`, SHA-256 `8f74213b56238c85a50a5329f77e06198771e70dd9a739779f4c02f65d971313`) and applies `strip-charsets.patch` (Git blob `fbdb39498ab7a150103a902bd10075411c1f0f`). It copies only the shared-library family into ROMFS. In bundle №54, `/lib/libiconv.so.2` resolves to `libiconv.so.2.6.1` in 41 profiles, including all 32 with dosfsck. A MIPS probe under QEMU loaded each packaged library and read version 1.17 from `_libiconv_version`. Its two image SHA-256 values were `6addc64f5bcc888c9842ee2e9fd73d72119b535add232316d87960a553c2d8b5` (40) and `971ab017d52a112a84e13bc8a17364f9979584bc6d1297018b64a3a1a486b005` (1).

The shared library's `lib/iconv.c` declares LGPL-2.1-or-later and refers to `COPYING.LIB`. The separately built command-line program's `src/iconv.c` declares GPL-3.0-or-later and the archive also contains a distinct libcharset `COPYING.LIB`. Preserve these scopes separately. The board ZIPs had no independently named libiconv notice under `Notices/`.

**Packet capture.** The 40 profiles containing `/usr/sbin/tcpdump` have version 4.99.7 and each contains `/lib/libpcap.so.1.10.4`, which carries the 1.10.4 version marker. Every tcpdump ELF lists `libpcap.so.1` and `libc.so.0` in `DT_NEEDED`; the libpcap ELF requires `libc.so.0`. The [libpcap SDK recipe](https://github.com/vipshmily/padavan-4.4/blob/c25283e915a2a00a763774dd255b14aff997285e/trunk/libs/libpcap/Makefile) selects the Linux backend and installs the shared library. The exact SDK archive `trunk/libs/libpcap/libpcap-1.10.4.tar.gz` matches Git blob `6ae7485520b106c34924e77ad4c7b042e21535bc` and SHA-256 `ed19a0383fad72e3ad435fd239d7cd80d64916b87269550159d20e47160ebe5f`.

The top-level BSD-3-Clause notice in that libpcap archive is byte-identical to the one in tcpdump 4.99.7. All 15 board ZIPs carrying tcpdump include that text under `Notices/`; its SHA-256 is `8a54594d257e14a5260ac770f1633516cb51e3fc28c40136ce2697014eda7afd`. The two libraries' source provenance remains separate, and the shared notice comparison does not enumerate every capture backend's file-level copyright.

These are child components of the pinned SDK or the shared donor. The Git IDs identify upstream source trees or blobs before Builder applies its patches. All four files below were extracted from all 43 images in bundle №54. Their version strings matched the source versions in the table; their ELF metadata distinguishes PCRE 8 from the separately built PCRE2 libraries.

| Component | Pinned source and scoped notice | ROMFS output and dependency |
| --- | --- | --- |
| [BusyBox](https://busybox.net/) 1.24.2 | SDK `trunk/user/busybox/busybox-1.24.x/`, Git tree `aacbdfc75eb1531a5d1516c6f1774fe24517e52f`; `LICENSE` (GPL-2.0-only for the BusyBox program) | `/bin/busybox` includes the configured applets; ELF dependency `libc.so.0`. Preserve the source and build configuration for the shipped applet set. |
| [iptables](https://www.netfilter.org/projects/iptables/) 1.8.7 | SDK `trunk/user/iptables/iptables-1.8.7/`, Git tree `a29c6c5ddc3306242fbe14a4363b2dbe1835b4a0`; `COPYING` and per-file terms. `iptables/iptables.c` declares GPL-2.0-or-later. | `/bin/xtables-multi`, ELF dependency `libc.so.0`. Review the linked extensions and their notices before assigning a binary-wide expression. |
| [dnsmasq](https://thekelleys.org.uk/dnsmasq/doc.html) 2.93 | Shared donor at `d2c5846299949c57a4e867284069900b561dd2a4`, `trunk/user/dnsmasq/dnsmasq-2.93.tar.xz`, SHA-256 `0c00d4e5c97c8306e5fb932b348b34269c9c29a0e7df0e8e82958b407092bc19`. `COPYING` and `COPYING-v3`; `src/dnsmasq.c` declares GPL-2.0-only OR GPL-3.0-only. | `/usr/sbin/dnsmasq` links to `libpcre.so.1` and `libc.so.0`. The [integration script](../.internal/firmware/overlay/padavan-4.4/scripts/integrate-dnsmasq-regex.py) stages the donor archive and its patches plus the Builder patch; include them in the source evidence. |
| [PCRE](https://www.pcre.org/) 8.45 | SDK `trunk/libs/libpcre/pcre-8.45.zip`, SHA-256 `5b709aa45ea3b8bb73052947200ad187f651a2049158fb5bbfed329e4322a977`; `pcre-8.45/LICENCE` (BSD-3-Clause for the named library scopes). | `/lib/libpcre.so.1.2.13` exposes the library used by dnsmasq; ELF dependency `libc.so.0`. Retain the PCRE 8 notice independently of the PCRE2 notice. |

## Important component-level findings

- **Dropbear:** the source archive includes code with different origins (Dropbear, LibTomCrypt, LibTomMath, OpenSSH, PuTTY and TweetNaCl). The root notice alone is not a complete license manifest.
- **NTFS-3G:** the filesystem tools/driver and fuse-lite library use different GPL/LGPL notices. Preserve both COPYING and COPYING.LIB, verify the exact LGPL version, and determine which components are actually shipped.
- **PCRE2:** the main library has the PCRE2 BSD license and exception; optional JIT code has a separate BSD-2-Clause license.
- **OpenSSL:** the main project is Apache-2.0, while the source bundle also carries a license for the bundled Text-Template Perl component.
- **getdns:** the archive includes Stubby, jsmn and yxml with their own license files; each needs attribution at component scope.
- **ZeroTier:** the main agent tree is MPL-2.0, but upstream LICENSE.txt excludes ext/ and nonfree/. Those directories retain separate terms; confirm that the build and redistribution scope excludes or separately clears them.
- **Active SSP toolchain:** the compiler, build-source and package-source release assets are now separate source-lock records. Component evidence identifies uClibc-ng, GCC, MPFR and Expat, while multiple package trees and the notice-to-installed-file mapping remain incomplete.
- **Padavan kernel/userspace:** Linux 4.4.x has a GPL-2.0-only baseline notice, but the 77,448-file pinned source snapshot combines kernel, userspace, libraries and vendor additions. Do not copy the kernel baseline onto the whole snapshot.
- **Vendor radio donors:** the inspected Ralink RT2860 and MediaTek MT7628 source files carry unpublished/confidential trade-secret notices. They are excluded from this active license pass and are not redistribution-cleared.
- **Retired toolchains:** their three obsolete source-lock rows are removed from the active inventory. Historical build/hash evidence stays under `docs/evidence/`; the SSP candidate-builder recipe remains active.

## CI enforcement

The repository audit requires every source-lock entry to have:
1. a non-empty legacy `license_inventory_status`;
2. a structured `license_review` disposition (`identified`, `partial`, `pending` or `excluded`);
3. a scope note;
4. source evidence for identified/partial results; and
5. an SPDX expression for `identified` results.

For tracked source archives, CI opens the exact pinned archive and verifies that every path in `archive_license_files` exists, is a regular file and is non-empty. This is a notice-presence/integrity check, not a legal review of every file in the archive.

## Release gate

Do not treat `partial`, `pending` or `excluded` entries as redistribution-cleared. Before publishing firmware or source bundles, complete the component-level inventory for those entries, determine which components are compiled or shipped, preserve all required notices, and document corresponding source-offer and relinking obligations where applicable.

This report is an engineering inventory, not legal advice or a legal opinion.
