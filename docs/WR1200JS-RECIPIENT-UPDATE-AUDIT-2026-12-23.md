# WR1200JS updates and recipient parity audit

Audit date: 2026-12-23. This records the latest shared firmware changes from
WR1200JS build updates and checks how the current recipient workflows stage,
verify and package them. Hardware acceptance remains a separate status.

## Shared WR1200JS update set

The December update batch, recorded in [the dependency update record](DEPENDENCY-UPDATES.md)
and [the 5 GHz WNM integration record](evidence/WR1200JS-WNM5G-INTEGRATION-2026-12-19.md), contains:

- The pinned GCC 10.5.0/uClibc 1.0.48 SSP toolchain. WR1200JS DoH links against
  its stack-protection runtime. Every release profile records the compiler
  receipt.
- OpenSSL 3.5.10 and curl 8.24.0. Profiles with QUIC also use nghttp2 1.71.0,
  nghttp3 1.20.0 and ngtcp2 1.27.0.
- PCRE2 10.50, Inadyn 2.13.0, Dropbear 2026.95 and tcpdump 4.99.7.
- The reviewed Zapret2 source snapshot.
- 802.11v BSS Transition Management on the 5 GHz MT7612E radio. It uses the
  existing Classic 802.11KV control and starts disabled.
- The WR1200JS Band Steering service and its checked driver protocol. Recipient
  workflows adapt the driver side where the radio ABI differs.
- The Classic service catalog and service tabs follow each board's enabled
  profile selectors. The build compares recipient Standard selectors with the
  WR1200JS Standard baseline, applies the documented USB-less exceptions, and
  verifies navigation after packaging. Mi Mini keeps its approved profile.
- The Classic service and profile baseline, including WireGuard, AmneziaWG,
  WG2, IPSet, Stubby, DoH, Privoxy, ZeroTier, Shadowsocks, WAN port assignment,
  service navigation and profile-specific IoT and SQM integration.

## Recipient workflow coverage

| Board | Shared package recipe | 5 GHz 802.11v | USB exception | Current audit result |
|---|---|---|---|---|
| WR1200JS | Dedicated pinned recipe | MT7612E preparation and final ROMFS gate | USB/IP included | The final-ROMFS version report and three-profile packager check are added locally. Current replacement build is pending. |
| Xiaomi Mi Mini R1CM | Board-specific radio and userspace recipe | MT7612E preparation plus final image report | USB and USB/IP included | The candidate artifact from run #51329192536 contains older OpenSSL, curl and Inadyn. The current workflow stages the shared versions, checks the final ROMFS and requires a successful 802.11v report in the release ZIP. |
| Xiaomi Mi Router 4 | Shared Classic recipe plus R4 image preparation | MT7612E WNM report generated and required by the packager | USB/IP excluded because the board has no USB port | Inadyn preparation, service-version report and final 802.11v report are added to the profile artifact. The IoT image from run #51329192536 failed before packaging. |
| ASUS RT-AC1200GU | Shared Classic recipe plus ASUS USB/WAN preparation | MT7612E preparation and final image gate | USB/IP included | Extracted profiles from run #51329192536 passed OpenSSL, curl, Dropbear and tcpdump checks, but carried Inadyn 2.12.0. The current recipe stages 2.13.0 and packages a per-profile service-version and 802.11v report. |
| SNR-CPE-ME1 | Shared Classic recipe plus SNR radio and WAN preparation | Original MT7610E BTM implementation (`tools/prepare-mt7610-wnm.py`) plus final image gate | USB/IP included | Run #51446795653 passed the WNM image gate for Standard, SQM and IoT and created the packager ZIP. BTM exchange and client roaming remain physically unverified. Included in the manual package bundle; no firmware Release is created. |
| Xiaomi Mi Router 3G v2 | Shared Classic recipe plus Xiaomi USB-less profile preparation | MT7612E preparation and final image gate | USB/IP excluded because the board has no USB port | The shared Inadyn recipe, profile-level service report and final 802.11v report are added to the profile package. |

The exact SNR donor source is pinned at
[nilabsent/padavan-ng revision d2c5846](https://github.com/nilabsent/padavan-ng/blob/d2c5846299949c57a4e867284069900b561dd2a4/trunk/proprietary/rt_wifi/rtpci/3.0.X.X/mt7610_ap/Makefile).
The WNM absence comes from that driver source and its build recipe. The SNR
port already has a separate MT7610 Band Steering protocol implementation. That
does not provide 802.11v.

## Evidence from the existing artifacts

The current SSP-era artifact for Mi Mini from [bundle run #51329192536](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/51329192536)
was inspected from its packaged TRX. It contains curl 8.9.0, Inadyn 2.12.0
and OpenSSL 1.1.1w. It contains Dropbear 2026.95. Its profile config leaves
QUIC and tcpdump disabled. The corrected workflow upgrades OpenSSL, curl and
Inadyn and checks the final ROMFS before making the release ZIP.

The same run's ASUS and SNR images were extracted and checked. All three
profiles on both boards passed the OpenSSL 3.5, curl 8.24, Dropbear 2026.95
and tcpdump 4.99.7 version checks. All six failed the Inadyn 2.13.0 check,
which confirms those artifacts still contained the older package. The new
shared preparation script fixes Inadyn for WR1200JS and the recipient recipes.

The active `CONFIG_FIRMWARE_*` selectors in the current Standard configs also
match WR1200JS for R4, ASUS, SNR and Xiaomi Mi Router 3G v2. R4 and Mi Router
3G v2 omit the USB, HID, NTFS-3G, U2EC and USB/IP selections recorded in their
board profiles. ASUS, SNR and Xiaomi Mi Router 3G v2 add the Shadowsocks server
selection. Mi Mini has its separately approved reduced service profile.
These differences are now checked by `tools/check-recipient-config-parity.py`
in the R4, ASUS, SNR and Xiaomi Mi Router 3G v2 build workflows.

Run #51329192536 is historical evidence for SHA `99ed9a2ff6`. It does not
verify the current local workflow edits. The final-ROMFS version gate now
writes `shared-service-versions.json`, each recipient packager requires that
report, and the Mi Mini release ZIP carries it. These changes still need a
fresh successful build for the current main revision.

## Current completion state

- The local Inadyn updater test passes for SHA verification, an exact 2.12.0
  base recipe, the 2.13.0 rewrite and repeated invocation.
- The local ROMFS version-gate test checks Inadyn, curl, Dropbear, tcpdump and
  OpenSSL. When QUIC is enabled it also checks the HTTP/3 marker. When DNSMasq
  regex is enabled it checks the PCRE2 10.50 runtime. It rejects old version
  markers and respects profile-disabled features.
- ASUS and Xiaomi Mi Router 3G v2 now prepare and verify MT7612E 802.11v.
  R4 and Mi Mini already have target and image checks for that radio. WR1200JS
  already carries the same update.
- The R4 and Mi Mini artifact gaps discovered during this review are closed:
  R4 now emits the report its packager already required, and Mi Mini packages
  a final image report instead of relying only on a kernel-module symbol check.
  ASUS now uses the report filename expected by the common recipient packager.
- SNR-CPE-ME1's MT7610E donor has no WNM; an original GPL-2.0-only BTM
  implementation now provides the separate driver path
  ([report](evidence/SNR-MT7610E-WNM-BTM-2026-12-23.md)). Run #51446795653
  passed target compile and final-image WNM gates for all three profiles.
  Physical BTM exchange and client roaming remain unverified. The SNR ZIP is
  included by the manual bundle packager; no firmware Release is created.
- Full CI has not yet verified the new local edits. No new firmware release
  has been published from these changes.
- The shared bundle path manifest includes the service, package and 802.11v
  gates for every affected board so a later change to those tools selects the
  appropriate build lane.
