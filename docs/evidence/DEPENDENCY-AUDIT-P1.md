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
also record OpenSSL 3.5.10. WR1200JS uses separate artifacts, and its
three images are not part of this count. Hardware port mapping
remains unverified.

Next, map remaining archive consumers and effective versions for each build lane.
Check additional advisories against that inventory and verify license
texts and notices in the distribution package. This checkpoint has not
established CVE or license coverage for all components or boards.
