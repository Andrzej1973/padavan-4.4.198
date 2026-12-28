# P1 dependency audit

This checkpoint covers two archived source versions. The source archive,
the effective version built for a board, and the version in its final
ROMFS are separate evidence. Keep older archives in the inventory until
their consumers are mapped.

| Component | Source evidence | Advisory evidence | License evidence |
| --- | --- | --- | --- |
| MiniUPnPd 2.3.14 | Archive under `sources/archives/`; `tools/prepare-miniupnpd.py` selects it | Outside the affected upstream range through 2.3.11 described for [CVE-2026-107159](https://security-tracker.debian.org/tracker/CVE-2026-107159). The older 2.3.6 archive also exists. Check which lanes can still select it. | Archive includes `miniupnpd-2.3.14/LICENSE`. |
| OpenSSL 3.5.10 | Archive under `sources/archives/` | [Upstream 3.5 release notes](https://www.openssl-library.org/news/openssl-3.5-notes/) identify 3.5.10 as a security patch release. Match effective versions and linked copies before crediting those fixes to an image. | Archive includes `openssl-3.5.10/LICENSE.txt` and a separate notice for bundled Text-Template. |

## MiniUPnPd build provenance

The WR1200JS build workflow invokes `tools/prepare-miniupnpd.py`
before compilation. That script verifies the 2.3.14 archive against
the source lock and replaces the SDK's 2.3.6 recipe. The recipient
workflow replays this same preparation step. This covers the source
selection for fresh WR1200JS and recipient builds in the manual bundle.
A reused image can predate the update, so verify its provenance and
effective version separately. The standalone MiniUPnPd runtime job also
selects 2.3.14. Its host result does not identify the binary in a TRX.

The [25 December bundle evidence](BUNDLE-2026-12-25.md) records
MiniUPnPd 2.3.14 for WR1200JS build 55, Xiaomi Mi WiFi Mini build 100
and SNR-CPE-ME1 build 103. The bundle was built at
`c57390cd7ebfd5ed16f1b757cb25526b19d084d2`. The Actions artifact list
identifies Mi Mini as a two-image package.

A follow-up inspection downloaded all 32 artifacts matching
`*-evidence` from the same run. Each contained a
`shared-service-versions.json` report with `success: true` and an
enabled MiniUPnPd binary checked against 2.3.14. Those reports cover
the 12 recipient boards. Mi Mini, Mi Router 3 NAND, Mi Router 3 SPI
and Newifi Mini each have Standard and SQM reports. The other eight
recipients each have Standard, SQM and IoT reports. All 32 reports
also record OpenSSL 3.5.10. The separate WR1200JS build 55 ZIP matched
the recorded SHA-256 `2b96da3bfd54458214ea344bea23ed58374e3572543837b04f1bbdce65ea9f42`.
Its Standard, SQM and IoT reports also passed for both components.
This accounts for all 35 profile reports for that run. Hardware port
mapping remains unverified.

## Distribution notice gap

The verified WR1200JS build 55 ZIP contains three files under
`Notices/`: the Dropbear license, the tcpdump license and the project
component notice. Neither the MiniUPnPd license nor the OpenSSL
license is a separate entry, and the corresponding repository
component notice has no MiniUPnPd or OpenSSL entry. The WR1200JS
packager uses the fixed notice inventory in `tools/wr1200js-notices.py`,
which explains why the upstream license files retained inside source
archives do not appear in this ZIP.

The WR1200JS packager now selects notices from the profile service
reports and reads the license texts from SHA-256 verified source
archives. It refuses an enabled version without a matching notice.
The historical notice validator is unchanged. Local checks covered
the three expected license texts and rejection of a mismatched
OpenSSL version. Local repackaging from the original [build 56
artifacts](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51812155108)
produced ZIP SHA-256
`811e50546292e42ba09e0b792239149a976e2cfb4d6cae1e5529b69d4c9cbf6d`.
All three TRX digests matched the published build 56 report. The ZIP
contained all three new notice files. This control ZIP stayed local.

The shared recipient packager uses the same notice selector and adds
the notice digests to its package checksum manifest. Local repackaging
of the three Mi Router 3G v2 profiles from run 51794147813 preserved
all three TRX digests and passed all 45 checksum entries, including
the three new notices. Control ZIP SHA-256:
`b4ed0288beb6586e03aae3f452b95b80e5baf4f20b40d62e49bded2ca18d6b45`.
This inspection covers ZIP entries only and is not a legal
compliance determination.

Next, map remaining archive consumers and effective versions for each build lane.
Check additional advisories against that inventory and verify license
texts and notices in the distribution package. This checkpoint has not
established CVE or license coverage for all components or boards.

All 32 recipient reports also passed for curl 8.24.0 and Dropbear
2026.95. The [upstream curl version advisory page](https://curl.se/docs/vuln-8.24.0.html)
listed no published vulnerabilities for that version at review time.
The shared packager now includes curl's COPYING from the pinned source.
Local WR1200JS #56 repackaging verified that entry (1,088 bytes).
The [Dropbear release notes](https://github.com/mkj/dropbear/releases/tag/DROPBEAR_2026.95)
describe a security fix with a dependency on the selected LibTomCrypt
implementation. The version marker alone does not verify this dependency.

The WR1200JS and shared recipient packagers now use the pinned Dropbear
2026.95 archive for the Dropbear, LibTomCrypt and LibTomMath notices.
The existing WR1200JS Dropbear notice is byte-identical to the archive
member. A local ZIP fixture verified all seven dependency notice payloads
and confirmed that an unrecognized Dropbear version blocks packaging.
A fresh full firmware bundle is still needed to verify the updated ZIP
contents across the board matrix.

The shared ZIP writer now checks that each intended notice is present
exactly once and matches its source bytes. The local CI fixture rejects
missing, extra, duplicate and altered notices. It also checks that the
writer removes a ZIP when its notice verification fails.

## Additional runtime notices

The shared packager now includes notices for In-a-dyn 2.13.0,
c-ares 1.34.9, NTFS-3G 2026.11.30, tcpdump 4.99.7 and PCRE2 10.50
when identified as enabled in a profile report. The local fixture
verified the SHA-256-pinned archives, both NTFS-3G license members, and
rejection of a DNSMasq regex profile without PCRE2 evidence. Fresh
board ZIP verification and the remaining advisory and license inventory
are open.

[Nilabsent watcher run 52073275723](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/52073275723)
passed. [Open notice #80](https://github.com/Andrzej1973/padavan-4.4.198/issues/80)
concerns libnfnetlink build setup and does not change this notice set.

### CI read-error regression

GNU grep's quiet mode can return success when one configuration file
matches and another cannot be read. The shared workflow predicate now
discards standard output and preserves grep's full scan and exit status.
The regression covers a matching file followed by a missing file, plus
absence, forbidden matches, and failed comparisons. The recipient replay
check passed for all 12 boards. Target build validation remains separate.

The December 27 ruleset check confirmed that `Protect main` applies
to `refs/heads/main` without bypass actors. It requires a pull request,
resolved review threads and the up-to-date `Repository checks` run.
The negative predicate regression is now part of that check, so it
runs on documentation and firmware PRs even when the firmware workflow
does not run.
