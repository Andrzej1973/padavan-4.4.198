# Dependency license audit

**Review date:** 2026-12-29

**Registry:** [`sources.lock.json`](../.internal/firmware/dependencies/sources.lock.json)

## Result

The source lock contains **43** source records:

| Disposition | Count | Meaning |
| --- | ---: | --- |
| Identified | 22 | A project-level SPDX expression was identified from pinned source notices or upstream project evidence. This is not a legal-compliance certification. |
| Partial | 14 | A baseline or selected component licenses are identified, but package/tree closure or notice-to-binary mapping still requires review. |
| Pending | 1 | No reliable license scope has yet been established for the imported historical project tree. |
| Excluded | 6 | Retired artifacts or explicitly distribution-restricted sources are outside this active review. Exclusion does not imply redistribution permission or clearance. |

Preserving a `COPYING`, `LICENSE` or `NOTICE` file proves that a notice was retained, not that every file in an archive has been inventoried or that firmware distribution satisfies every license obligation. The active SSP source build publishes three separately pinned assets (the compiler candidate plus build-source and package-source archives); the latter two were missing from the first source-lock inventory and are now tracked independently.

## Source-by-source disposition

| Source ID | Review | SPDX expression | Scope / remaining work |
| --- | --- | --- | --- |
| `usb-modeswitch` | identified | `GPL-2.0-or-later` | Upstream program license is GPL-2.0-or-later; retain COPYING in source and binary redistributions. |
| `usb-modeswitch-data` | identified | `GPL-2.0-or-later` | The data package is published under GPL-2.0-or-later; its pinned COPYING file is retained. |
| `project-history` | pending | `not assigned` | Historical repository import; recursively inventory the licenses of the imported source tree and copied components before treating it as distributable. |
| `padavan-kernel-userspace-base` | partial | `not assigned` | The pinned Linux 4.4.x COPYING confirms a GPL-2.0-only kernel baseline; the broader Padavan record also contains userspace, libraries and vendor additions, so no tree-wide SPDX expression is safe. |
| `nilabsent-package-and-mt7620-radio-donor` | excluded | `not assigned` | Excluded from active clearance after the pinned Ralink RT2860/RT_WIFI source header was found to describe unpublished/confidential trade-secret code and require prior written consent for alteration. No redistribution permission was verified; exclusion is not clearance. |
| `mt7628-vendor-radio-donor` | excluded | `not assigned` | Excluded from active clearance after the pinned MediaTek MT7628 source header was found to describe unpublished/confidential trade-secret code and require prior written consent for alteration. No redistribution permission was verified; exclusion is not clearance. |
| `mipsel-linux-uclibc-toolchain` | excluded | `not assigned` | Retired and superseded by `toolchain-source-ssp-v1`; excluded from the active toolchain review. No package-level license conclusion is made for this historical archive. |
| `pcre2` | partial | `not assigned` | PCRE2 main library uses BSD-3-Clause WITH PCRE2-exception; optional JIT compiler is separately BSD-2-Clause. Record both scopes for archive/binary redistribution. |
| `c-ares-security-update` | identified | `MIT` | Pinned c-ares source identifies the MIT license; retain LICENSE.md with source and binary redistributions. |
| `ntfs-3g-security-update` | partial | `not assigned` | NTFS tools/driver and fuse-lite library have different GPL/LGPL notices. Preserve COPYING and COPYING.LIB; verify exact LGPL version and which components are shipped in the firmware before recording a combined SPDX expression. |
| `miniupnpd-update` | identified | `BSD-3-Clause` | MiniUPnP upstream declares BSD-3-Clause; retain the archive LICENSE notice. |
| `inadyn-wr1200js-candidate` | identified | `GPL-2.0-or-later` | In-a-Dyn upstream source headers and COPYING use GPL version 2 or, at the user's option, any later version. |
| `pcre2-wr1200js-candidate` | partial | `not assigned` | PCRE2 main library uses BSD-3-Clause WITH PCRE2-exception; optional JIT compiler is separately BSD-2-Clause. Record both scopes for archive/binary redistribution. |
| `https-dns-proxy-wr1200js-candidate` | identified | `MIT` | The upstream LICENSE is MIT and is preserved in the archive and repository license evidence directory. |
| `https-dns-proxy-donor-archive` | identified | `MIT` | The preserved donor archive is accompanied by the same upstream MIT notice retained at sources/licenses/https-dns-proxy-LICENSE. |
| `mipsel-linux-uclibc-control-toolchain` | excluded | `not assigned` | Retired and superseded by `toolchain-source-ssp-v1`; excluded from the active toolchain review. No package-level license conclusion is made for this historical archive. |
| `mbedtls` | identified | `Apache-2.0 OR GPL-2.0-or-later` | Mbed TLS 2.28.8 is dual-licensed; preserve the complete LICENSE and make the selected license path explicit for downstream distributions. |
| `libqrencode` | identified | `LGPL-2.1-or-later` | Pinned libqrencode source states LGPL-2.1-or-later; preserve COPYING and comply with the applicable library relinking/source obligations. |
| `wireguard-tools-build-archive` | identified | `GPL-2.0-only` | WireGuard tools upstream states GPLv2; preserve COPYING with source and binary distributions. |
| `amneziawg-tools-build-archive` | identified | `GPL-2.0-only` | The pinned AmneziaWG tools fork includes GPL version 2 COPYING; retain the upstream notice. |
| `wr1200js-source-candidate-toolchain` | excluded | `not assigned` | Retired and superseded by `toolchain-source-ssp-v1`; excluded from the active toolchain review. No package-level license conclusion is made for this historical archive. |
| `mipsel-linux-uclibc-ssp-toolchain` | partial | `not assigned` | The active SSP build log identifies crosstool-NG 1.26.0, GCC 10.5.0, uClibc-ng 1.0.48, binutils 2.40, GDB 13.2 and support packages. Some component licenses are identified and notices are staged under `share/licenses`, but notice-to-package/binary mapping is incomplete; no umbrella SPDX expression is safe. |
| `mipsel-linux-uclibc-ssp-build-sources` | partial | `not assigned` | SHA-pinned source bundle for crosstool-NG 1.26.0, uClibc-ng 1.0.48, Linux 4.4.198 input and the build recipe; exact sources are retained, but full per-component notice review remains open. |
| `mipsel-linux-uclibc-ssp-package-sources` | partial | `not assigned` | SHA-pinned package-source cache contains GMP 6.2.1, MPFR 4.2.1, MPC 1.2.1, Expat 2.5.0, ncurses 6.4, binutils 2.40, GCC 10.5.0 and GDB 13.2; multiple notice scopes remain to be mapped per package. |
| `vlmcsd-svn1113-build-archive` | excluded | `not assigned` | License inventory intentionally omitted at repository-owner direction. This is an administrative exclusion, not a finding that redistribution is permitted. |
| `eudev-evidence-build-archive` | partial | `not assigned` | The upstream eudev project declares GPL-2.0; the archive's embedded/shared-library and compatibility components still need component-level review before declaring the complete source bundle cleared. |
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
| `ndisc6-build-source` | identified | `GPL-2.0-only` | The ndisc6 1.0.8 source identifies GPL version 2; retain COPYING. |
| `zerotier-one-build-source` | partial | `not assigned` | The main ZeroTier agent tree is MPL-2.0, but LICENSE.txt excludes ext/ and nonfree/. Those subtrees retain separate terms; confirm that the build and redistribution scope excludes or separately clears them. |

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

GMP, MPC, crosstool-NG's own source tree, GDB and the full binutils/ncurses file-level notice closure still need exact-archive extraction and mapping. The active toolchain therefore remains `partial`; do not place a single SPDX expression on the toolchain bundle.

### Kernel and userspace boundary

The exact Padavan revision `c25283e915a2a00a763774dd255b14aff997285e` contains `trunk/linux-4.4.x/COPYING`, which states GPL version 2 only as the Linux kernel baseline. The same Padavan source record also spans userspace, libraries, tools, firmware and vendor additions. Individual kernel files and UAPI headers can have specific compatible licenses/exceptions. The correct result is a **partial tree-level inventory**, not a whole-tree `GPL-2.0-only` claim. A release-grade manifest still needs to separate the configured kernel build closure, target userspace packages and non-built source baggage.

### Excluded source scope

The two pinned radio donor snapshots are excluded from this active SPDX review because their inspected vendor source headers explicitly describe unpublished/confidential trade-secret material and require prior written consent for alteration. No public redistribution license or written permission was verified here. The records remain **not cleared**; exclusion does not mean the code is redistributable. Historical non-active toolchain archives are likewise excluded from the active SSP pass, not reclassified as licensed.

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
- **Retired toolchains:** three historical toolchain records are excluded from the active audit because firmware now selects the owned SSP release; their historical metadata is retained and their distribution status is not cleared.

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
