# Dependency license audit

**Review date:** 2026-12-29  
**Registry:** [`sources.lock.json`](../.internal/firmware/dependencies/sources.lock.json)

## Result

The source lock contains **41** source records:

| Disposition | Count | Meaning |
| --- | ---: | --- |
| Identified | 22 | A project-level SPDX expression was identified from pinned source notices or upstream project evidence. This is not a legal-compliance certification. |
| Partial | 10 | The main project license is identified, but the archive contains separately licensed or bundled components still requiring component-level review. |
| Pending | 8 | No safe package-level expression is assigned; the source tree or toolchain needs a deeper file/package inventory. |
| Excluded | 1 | Inventory omitted at repository-owner direction; this does not imply redistribution permission. |

Preserving a `COPYING`, `LICENSE` or `NOTICE` file proves that a notice was retained, not that every file in an archive has been inventoried or that firmware distribution satisfies every license obligation.

## Source-by-source disposition

| Source ID | Review | SPDX expression | Scope / remaining work |
| --- | --- | --- | --- |
| `usb-modeswitch` | identified | `GPL-2.0-or-later` | Upstream program license is GPL-2.0-or-later; retain COPYING in source and binary redistributions. |
| `usb-modeswitch-data` | identified | `GPL-2.0-or-later` | The data package is published under GPL-2.0-or-later; its pinned COPYING file is retained. |
| `project-history` | pending | `not assigned` | Historical repository import; recursively inventory the licenses of the imported source tree and copied components before treating it as distributable. |
| `padavan-kernel-userspace-base` | pending | `not assigned` | Large pinned kernel/userspace tree with mixed upstream and vendor-origin files; file/component-level scanning is required before assigning a tree-wide expression. |
| `nilabsent-package-and-mt7620-radio-donor` | pending | `not assigned` | Donor repository and selected radio subtree are not fully inventoried; determine exact copied files and their notices before assigning a package-level expression. |
| `mt7628-vendor-radio-donor` | pending | `not assigned` | Vendor radio source subtree needs file-level copyright and license review; retained vendor notices alone do not establish complete redistribution obligations. |
| `mipsel-linux-uclibc-toolchain` | pending | `not assigned` | Retired toolchain archive; compiler, binutils, libc, headers and runtime components need per-package license inventory. It is not the current selected toolchain. |
| `pcre2` | partial | `not assigned` | PCRE2 main library uses BSD-3-Clause WITH PCRE2-exception; optional JIT compiler is separately BSD-2-Clause. Record both scopes for archive/binary redistribution. |
| `c-ares-security-update` | identified | `MIT` | Pinned c-ares source identifies the MIT license; retain LICENSE.md with source and binary redistributions. |
| `ntfs-3g-security-update` | partial | `not assigned` | NTFS tools/driver and fuse-lite library have different GPL/LGPL notices. Preserve COPYING and COPYING.LIB; verify exact LGPL version and which components are shipped in the firmware before recording a combined SPDX expression. |
| `miniupnpd-update` | identified | `BSD-3-Clause` | MiniUPnP upstream declares BSD-3-Clause; retain the archive LICENSE notice. |
| `inadyn-wr1200js-candidate` | identified | `GPL-2.0-or-later` | In-a-Dyn upstream source headers and COPYING use GPL version 2 or, at the user's option, any later version. |
| `pcre2-wr1200js-candidate` | partial | `not assigned` | PCRE2 main library uses BSD-3-Clause WITH PCRE2-exception; optional JIT compiler is separately BSD-2-Clause. Record both scopes for archive/binary redistribution. |
| `https-dns-proxy-wr1200js-candidate` | identified | `MIT` | The upstream LICENSE is MIT and is preserved in the archive and repository license evidence directory. |
| `https-dns-proxy-donor-archive` | identified | `MIT` | The preserved donor archive is accompanied by the same upstream MIT notice retained at sources/licenses/https-dns-proxy-LICENSE. |
| `mipsel-linux-uclibc-control-toolchain` | pending | `not assigned` | Retired historical toolchain; compiler, libc, binutils, headers and runtime package licenses have not been independently inventoried. |
| `mbedtls` | identified | `Apache-2.0 OR GPL-2.0-or-later` | Mbed TLS 2.28.8 is dual-licensed; preserve the complete LICENSE and make the selected license path explicit for downstream distributions. |
| `libqrencode` | identified | `LGPL-2.1-or-later` | Pinned libqrencode source states LGPL-2.1-or-later; preserve COPYING and comply with the applicable library relinking/source obligations. |
| `wireguard-tools-build-archive` | identified | `GPL-2.0-only` | WireGuard tools upstream states GPLv2; preserve COPYING with source and binary distributions. |
| `amneziawg-tools-build-archive` | identified | `GPL-2.0-only` | The pinned AmneziaWG tools fork includes GPL version 2 COPYING; retain the upstream notice. |
| `wr1200js-source-candidate-toolchain` | pending | `not assigned` | Retired generated toolchain bundle. Installed notices and source archives are preserved, but per-component/package attribution and distribution obligations remain unfinished. |
| `mipsel-linux-uclibc-ssp-toolchain` | pending | `not assigned` | Current owned toolchain source release contains multiple packages (GCC, uClibc, binutils, kernel headers and associated components); no single SPDX expression is safe until the archive package and notice inventory is complete. |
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

## Important component-level findings

- **Dropbear:** the source archive includes code with different origins (Dropbear, LibTomCrypt, LibTomMath, OpenSSH, PuTTY and TweetNaCl). The root notice alone is not a complete license manifest.
- **NTFS-3G:** the filesystem tools/driver and fuse-lite library use different GPL/LGPL notices. Preserve both COPYING and COPYING.LIB, verify the exact LGPL version, and determine which components are actually shipped.
- **PCRE2:** the main library has the PCRE2 BSD license and exception; optional JIT code has a separate BSD-2-Clause license.
- **OpenSSL:** the main project is Apache-2.0, while the source bundle also carries a license for the bundled Text-Template Perl component.
- **getdns:** the archive includes Stubby, jsmn and yxml with their own license files; each needs attribution at component scope.
- **ZeroTier:** the main agent tree is MPL-2.0, but upstream LICENSE.txt excludes ext/ and nonfree/. Those directories retain separate terms; confirm that the build and redistribution scope excludes or separately clears them.
- **Toolchains and Padavan/vendor donor trees:** no umbrella SPDX identifier is assigned. GCC, uClibc, binutils, Linux headers, vendor radio code and copied donor components require an inventory tied to the exact selected archive/commit.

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
