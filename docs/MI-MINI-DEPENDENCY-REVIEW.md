# Mi Mini profile review

Historical package and dependency review. See the [project status](PROJECT-STATUS.md) for the published Mi Mini pre-release and current validation limits.

## Owner update — 2026-11-07

The owner requested enabling the recommended additional LPR printing path:
`.internal/firmware/boards/profiles/mi-mini.config` now selects `CONFIG_FIRMWARE_INCLUDE_LPRD=y`.
RAW printing reuses the existing USB `p910nd` mechanism; U2EC stays excluded.
This is package inclusion in an unbuilt candidate, not a runtime service start
or proof of printer compatibility. Before image acceptance verify LPRng and
p910nd packaging, `CONFIG_USB_PRINTER`, authenticated existing UI controls,
boot/hotplug recovery and LAN/approved-VPN-only access in both operating modes.
Do not publish printing on WAN, guest or IoT without explicit policy.

WR1200JS remains the active project. Mi Mini work is deferred until WR1200JS
acceptance, including the four required final variants. This plan records
future Router/Repeater requirements: manual uplinks before automatic health
selection, Ethernet printers accessed directly where possible, and mandatory
per-board IoT acceptance gates. No Mi Mini build is enabled here.

## Historical review — 2026-10-09

Supplied file SHA256: `73222454d22e88f8075a2bc047024e192ec63f0e8e3b8f4e440427bb99ac2442`.

Profile preserves supplied MT7620/MI-MINI board identity, IPv6, USB/filesystems, SSH, AmneziaWG, OpenSSL 3.5, Curl, WPAD and compressed-memory selections. NTFS-3G has FUSE; Dropbear fast code has Dropbear; swap support stays enabled for compressed-memory use. Supplied QUIC had Curl/OpenSSL 3.5 dependencies satisfied, but is commented in the reduced profile. exFAT selects FAT support and EXT4 filesystem tooling is derived by target recipes; separate legacy filesystem flags need not be enabled merely to duplicate those selections.

In the October profile, these independent packages were commented out: UVC, LPRD, U2EC, HDPARM, EOIP, QUIC and EAP_PEAP. The November update enabled LPRD in the current candidate. The EAP selector adds PEAP/TTLS/MSCHAPv2 to wpa_supplicant; personal WPA/WPA2 does not require these enterprise methods. Re-enable it if the upstream network actually uses enterprise authentication. Heavy storage/download/media selectors remain documented and disabled. WPAD means proxy auto-discovery/PAC support, not a Wi-Fi roaming daemon.

This is a dependency-reviewed candidate, not a compilable or runtime-verified Mi Mini port. Legacy 3.4 radio selections remain explicitly marked as references; integrated MT7620 2.4 GHz support under the selected 4.4 vendor tree still needs porting. WR1200JS-specific preparation scripts also require board-aware integration before this profile can enter the image matrix. No Mi Mini build or remote changes were performed. AP-client coexistence, Band Steering, RSSI Kick, automatic reconnect and both router/repeater modes require actual driver and device verification.

## Stock profile preservation inventory

Comparison of explicit enabled firmware options in the supplied reference
and the current Mi Mini candidate. Both enable LPRD. Options enabled only
in the candidate: `CONFIG_FIRMWARE_INCLUDE_AMNEZIAWG`, `CONFIG_FIRMWARE_INCLUDE_LANG_UK`, `CONFIG_FIRMWARE_INCLUDE_OPENSSL_35`.

The following options are enabled in the reference and are missing or
disabled in the candidate:

- `CONFIG_FIRMWARE_INCLUDE_DDNS_SSL`
- `CONFIG_FIRMWARE_INCLUDE_DNSCRYPT`
- `CONFIG_FIRMWARE_INCLUDE_DOH`
- `CONFIG_FIRMWARE_INCLUDE_EAP_PEAP`
- `CONFIG_FIRMWARE_INCLUDE_EOIP`
- `CONFIG_FIRMWARE_INCLUDE_FTPD`
- `CONFIG_FIRMWARE_INCLUDE_FTPD_SSL`
- `CONFIG_FIRMWARE_INCLUDE_HDPARM`
- `CONFIG_FIRMWARE_INCLUDE_LUA`
- `CONFIG_FIRMWARE_INCLUDE_MINIDLNA`
- `CONFIG_FIRMWARE_INCLUDE_QUIC`
- `CONFIG_FIRMWARE_INCLUDE_SFTP`
- `CONFIG_FIRMWARE_INCLUDE_SMBD`
- `CONFIG_FIRMWARE_INCLUDE_STUBBY`
- `CONFIG_FIRMWARE_INCLUDE_TRANSMISSION`
- `CONFIG_FIRMWARE_INCLUDE_TRANSMISSION_WEB_CONTROL`
- `CONFIG_FIRMWARE_INCLUDE_U2EC`
- `CONFIG_FIRMWARE_INCLUDE_UVC`
- `CONFIG_FIRMWARE_INCLUDE_XUPNPD`

Each item needs a board-specific compatibility and size decision before
acceptance. The comparison covers source selectors. Effective config,
packaged binaries, listeners, and hardware behavior require separate checks.

### Profile generator provenance

Running the original reduced-profile generator in memory from the supplied
reference does not reproduce the current candidate. Its result enables
15 selectors missing from the candidate: CONFIG_FIRMWARE_INCLUDE_DDNS_SSL, CONFIG_FIRMWARE_INCLUDE_DNSCRYPT, CONFIG_FIRMWARE_INCLUDE_DOH, CONFIG_FIRMWARE_INCLUDE_EAP_PEAP, CONFIG_FIRMWARE_INCLUDE_EOIP, CONFIG_FIRMWARE_INCLUDE_FTPD, CONFIG_FIRMWARE_INCLUDE_FTPD_SSL, CONFIG_FIRMWARE_INCLUDE_HDPARM, CONFIG_FIRMWARE_INCLUDE_LUA, CONFIG_FIRMWARE_INCLUDE_QUIC, CONFIG_FIRMWARE_INCLUDE_SFTP, CONFIG_FIRMWARE_INCLUDE_STUBBY, CONFIG_FIRMWARE_INCLUDE_U2EC, CONFIG_FIRMWARE_INCLUDE_UVC, CONFIG_FIRMWARE_INCLUDE_XUPNPD.
The current candidate enables 3 selectors absent from the
generated result: CONFIG_FIRMWARE_INCLUDE_AMNEZIAWG, CONFIG_FIRMWARE_INCLUDE_LANG_UK, CONFIG_FIRMWARE_INCLUDE_OPENSSL_35. Both retain LPRD.

Keep the supplied reference intact. A future candidate build needs an
explicit profile input and an effective configuration report so that
preservation decisions can be checked against the resulting image.

### USB print image evidence

The Mi Mini catalog entry has no image recipe and is disabled. Its
LPRD selector confirms the requested configuration only. The tracked
USB printer kernel setting belongs to WR1200JS and gives no evidence for
the Mi Mini kernel. A Mi Mini image check must verify the effective
`CONFIG_USB_PRINTER` setting, the matching `usblp` module if modular,
the RAW p910nd and LPR/LPD executables, and their launch controls.
Live USB hotplug and simultaneous service checks remain pending.

### Donor flash layout comparison

The Hadzhioglu and niLabSent snapshots use identical 16 MiB layouts for
their XIAOMI and XIAOMI-U-Boot Mi Mini variants. Checked contiguous ranges
cover Bootloader, Config, Factory, Firmware and Storage. The donor
Firmware range starts at 0x50000 and has size 0xF70000 (16,187,392 bytes).
Its end is 0xFC0000, the start of Storage. This is donor evidence. The
R1CM bootloader's accepted image format and live MTD layout still need
confirmation before adopting a size limit for this port.
The [local R1CM archive inspection](MI-MINI-USER-FILES-2026-10-18.md)
found HDR1 containers with embedded uImages and OEM scripts referring to
OS1 or firmware/firmware2. The donor's single Firmware partition and the
OEM update container therefore require separate evidence. Do not use
the donor size alone to admit a stock-updater image.
