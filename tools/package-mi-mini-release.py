#!/usr/bin/env python3
"""Build the Xiaomi Mi Mini (R1CM) release ZIP and release notes from a CI build.

Layout: MiMini/ with Xiaomi-MiMini-R1CM-Padavan-4.4.198-build<N>.trx, the
matching .config and Інструкція.md, plus SHA256SUMS. The release is marked as
not tested on a physical router until a device acceptance is recorded.

Usage: package-mi-mini-release.py TRX TRX_SHA256_FILE CONFIG BUILD REVISION TOOLCHAIN SERVICE_VERSIONS WNM_IMAGE_REPORT OUTPUT_DIR
"""
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

REPO_URL = "https://github.com/Andrzej1973/padavan-4.4.198"
FIRMWARE_LIMIT = 0xF70000  # Padavan Firmware partition of the R1CM SPI16M layout
TOOLCHAIN_SHA256 = "96aef96e44acadb0e84a11acdbd164f4a5b2f3803310a70431642d31f2850b1f"
TOOLCHAIN_ARCHIVE = "mipsel-linux-uclibc-source-candidate.tar.xz"
WARNING = ("> **NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE.** "
           "The image passed compilation and automated CI checks only. Flash it only if you have a recovery "
           "method that works without the installed firmware, such as an SPI programmer or UART.")
FEATURES = """- **Classic WebUI** with Ukrainian, English and Russian languages.
- **Modes:** router, wired access point and 2.4 ↔ 5 GHz repeater. Select the repeater uplink manually or automatically, with priority for either band. WAN can be assigned to any physical port.
- **5 GHz (MT7612E):** 802.11k/v/r. The “802.11KV” and “802.11R” switches are on the 5 GHz page and are off by default.
- **2.4 GHz (MT7620A):** no 802.11k/v/r because the driver does not support them.
- **Band Steering:** one service for both bands. The 2.4 GHz driver includes the MT7612E Band Steering code, so both radios use the same protocol. The switch is on the 2.4 GHz page and is off by default. Both bands require the same SSID and security settings.
- **Printing:** USB printers through RAW (p910nd, port 9100) and LPR, LAN only. The printer page lists network printers on the LAN.
- **USB/IP:** share USB devices, including printers and multifunction devices, with a computer on the LAN. Off by default. Controls and device list are on the printer page.
- **VPN:** WireGuard and AmneziaWG clients and servers, a separate WG2 server, saved client profiles, and file or QR code export. PPTP and L2TP are not included.
"""
# Listed only when the build configuration enables them, so the notes cannot
# promise a service that the image does not have.
SERVICES = (
    ("DROPBEAR", "SSH (Dropbear 2026.95)"),
    ("HTTPS", "HTTPS"),
    ("IPSET", "IPSet"),
    ("ZAPRET2", "Zapret2 1.0.9"),
    ("CURL", "curl 8.24.0"),
)
# Everything FEATURES promises that depends on an option.
REQUIRED = ("LPRD", "USBIP", "WIREGUARD", "AMNEZIAWG", "WR_BAND_STEERING")


def features(config):
    def on(name):
        return re.search(rf"^CONFIG_FIRMWARE_INCLUDE_{name}=y$", config, re.M)

    missing = [name for name in REQUIRED if not on(name)]
    if missing:
        raise ValueError("The release notes promise features the build does not have: " + ", ".join(missing))
    services = [text for name, text in SERVICES if on(name)] + ["DDNS (Inadyn 2.13.0)"]
    disks = [name for option, name in (("EXFAT", "exFAT"), ("EXT4", "ext4"))
             if re.search(rf"^CONFIG_FIRMWARE_ENABLE_{option}=y$", config, re.M)]
    if on("NTFS_3G"):
        disks.append("NTFS")
    return (FEATURES
            + f"- **USB storage:** the router mounts {', '.join(['FAT'] + disks)} drives. File sharing servers are not included.\n"
            + f"- **Services:** {', '.join(services)}.\n")


def package(trx_path, sha_path, config_path, build, revision, toolchain_path,
            service_versions_path, wnm_report_path, output_dir):
    if not re.fullmatch(r"[0-9a-f]{40}", revision) or not re.fullmatch(r"[0-9]+", build):
        raise ValueError("Expected the full source revision and a numeric build")
    trx = trx_path.read_bytes()
    digest = hashlib.sha256(trx).hexdigest()
    if sha_path.read_text().split()[0] != digest:
        raise ValueError("TRX differs from the CI checksum")
    toolchain_fields = toolchain_path.read_text(encoding="ascii").split()
    if toolchain_fields != [TOOLCHAIN_SHA256, TOOLCHAIN_ARCHIVE]:
        raise ValueError("Mi Mini firmware was not built with the pinned SSP toolchain")
    service_versions = json.loads(service_versions_path.read_text(encoding="utf-8"))
    if service_versions.get("board") != "MI-MINI" or service_versions.get("success") is not True:
        raise ValueError("Mi Mini shared-service version report failed or belongs to another board")
    expected_services = {
        "inadyn": (True, "2.13.0"),
        "curl": (True, "8.24.0"),
        "dropbear": (True, "2026.95"),
        "openssl": (True, "3.5.10"),
        "tcpdump": (False, "4.99.7"),
    }
    for service, (enabled, version) in expected_services.items():
        actual = service_versions.get("services", {}).get(service, {})
        if actual.get("enabled") is not enabled or actual.get("expected_version") != version:
            raise ValueError(f"Mi Mini shared-service report does not verify {service} {version}")
    wnm_report = json.loads(wnm_report_path.read_text(encoding="utf-8"))
    if wnm_report.get("model") != "MI-MINI" or wnm_report.get("success") is not True:
        raise ValueError("Mi Mini 5 GHz 802.11v image report failed or belongs to another board")
    if not 64 <= len(trx) <= FIRMWARE_LIMIT or trx[36:44] != b"MI-MINI\0":
        raise ValueError("TRX is not a Mi Mini image within the Padavan Firmware partition")
    included = features(config_path.read_text(encoding="utf-8"))
    base = f"Xiaomi-MiMini-R1CM-Padavan-4.4.198-build{build}"
    run = f"{REPO_URL}/commit/{revision}"
    guide = f"""# Xiaomi Mi WiFi Mini (R1CM) — Padavan 4.4.198, збірка №{build}

{WARNING}

Ревізія: `{revision}`. [Коміт]({run})

SHA-256 файлу `{base}.trx`: `{digest}`.
Розмір: {len(trx)} байтів. Він вміщується в розділ Firmware розмітки Padavan для R1CM (до 0xF70000).

## Склад

{included}
## Перевірені версії служб

OpenSSL 3.5.10, curl 8.24.0 (QUIC disabled), Inadyn 2.13.0 and Dropbear 2026.95. The service-version report is included as `shared-service-versions.json`. `wifi-5g-wnm-image.json` verifies the 802.11v driver handlers, Classic control, backend and factory-off state in the compiled image.
## Changes compared with build #92

Rebuilt with the pinned SSP toolchain. Updated OpenSSL to 3.5.10, curl to 8.24.0 with QUIC disabled in this profile, Inadyn to 2.13.0 and Dropbear to 2026.95. tcpdump is disabled in this profile. The Ethernet sockets now report cable, speed and traffic to the router services, so the Internet page shows the WAN cable and the address is renewed after the cable is plugged back in. The kernel now has NAT, traffic shaping, IP sets, the Reset button, the watchdog and the FAT, exFAT, ext4 and FUSE file systems. `shared-service-versions.json` records the successful final-ROMFS version gate. `wifi-5g-wnm-image.json` records the source and final-ROMFS 802.11v image checks. Existing Mi Mini radio, repeater, VPN, USB/IP, printing and WebUI integrations are retained.

## Що не перевірено

- **Встановлення.** Оновлення з Padavan 3.4 через сторінку оновлення мікропрограми не перевірене. Не перевірена й сумісність збережених налаштувань.
- **Відновлення.** Breed відсутній, відновлення через штатний U-Boot Xiaomi не підтверджено.
- **Робота на роутері.** Не перевірені запуск обох радіо, трафік у всіх режимах, автоматичний вибір діапазону репітера, усі порти Ethernet, друк, USB/IP, 802.11k/v/r, Band Steering, тунелі VPN.

## Перед спробою

1. Збережіть резервну копію налаштувань Padavan.
2. Скопіюйте з роутера розділи **Factory** (калібрування радіо й MAC-адреси) і **Config**. Номери розділів дивіться в `cat /proc/mtd`, наприклад `dd if=/dev/mtdN of=/tmp/factory.bin`.
3. Звірте SHA-256 файлу TRX з наведеним вище.

Файл `.config` містить параметри збірки прошивки.
"""
    files = {f"MiMini/{base}.trx": trx, f"MiMini/{base}.config": config_path.read_bytes(),
             "MiMini/toolchain-sha256.txt": toolchain_path.read_bytes(),
             "MiMini/Інструкція.md": guide.encode("utf-8"), "SHA256SUMS": f"{digest}  MiMini/{base}.trx\n".encode()}
    files["MiMini/shared-service-versions.json"] = service_versions_path.read_bytes()
    files["MiMini/wifi-5g-wnm-image.json"] = wnm_report_path.read_bytes()
    output_dir.mkdir(parents=True, exist_ok=True)
    archive_path = output_dir / f"{base}-untested.zip"
    with zipfile.ZipFile(archive_path, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items():
            entry = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, data)
    archive_sha = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    notes = f"""## Xiaomi Mi WiFi Mini (R1CM) — Padavan 4.4.198 build #{build}

{WARNING}

The ZIP contains a **MiMini** folder with the firmware image, build configuration, toolchain receipt and instructions, plus a SHA256SUMS file.

- TRX SHA-256: {digest}. Size: {len(trx)} bytes.
- Outer ZIP SHA-256: {archive_sha}.
- Source revision: {revision}.
- Toolchain-source-ssp-v1 archive SHA-256: {TOOLCHAIN_SHA256}.

### Changes since build #92

Compare source history with [Mi Mini build #92](https://github.com/Andrzej1973/padavan-4.4.198/compare/mi-mini-r1cm-build92...{revision}).

Rebuilt with the pinned SSP toolchain. Updated OpenSSL to 3.5.10, curl to 8.24.0 with QUIC disabled, Inadyn to 2.13.0 and Dropbear to 2026.95. tcpdump remains disabled in the Mi Mini profile.

Fixed the router role: the kernel now has NAT, traffic shaping and IP sets, and the Ethernet sockets report cable, speed and traffic, so the Internet page shows the WAN cable and the address is renewed after the cable is plugged back in. Fixed the Reset button, the watchdog, the 2.4 GHz amplifier setting and USB storage (FAT, exFAT, ext4 and FUSE file systems).

The package includes successful final-ROMFS service-version and 5 GHz 802.11v image reports, plus the compiler receipt and exact build revision.

### Included features

{included}"""
    (output_dir / "release-notes.md").write_text(notes, encoding="utf-8")
    (output_dir / "release.json").write_text(json.dumps({
        "build": build, "revision": revision, "archive": archive_path.name, "archive_sha256": archive_sha,
        "trx_sha256": digest, "tag": f"mi-mini-r1cm-build{build}",
        "toolchain_release": "toolchain-source-ssp-v1", "toolchain_archive_sha256": TOOLCHAIN_SHA256,
        "service_versions_sha256": hashlib.sha256(service_versions_path.read_bytes()).hexdigest(),
        "wifi_5g_wnm_report_sha256": hashlib.sha256(wnm_report_path.read_bytes()).hexdigest(),
        "title": f"Xiaomi Mi WiFi Mini (R1CM) Padavan 4.4.198 — build #{build} (NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE)",
        "prerelease": False,
        "hardware_tested": False,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{archive_path.name} {archive_sha}")
    return archive_path


if __name__ == "__main__":
    if len(sys.argv) != 10:
        raise SystemExit(__doc__)
    trx, sha, config, build, revision, toolchain, service_versions, wnm_report, output = sys.argv[1:]
    package(Path(trx), Path(sha), Path(config), build, revision, Path(toolchain),
            Path(service_versions), Path(wnm_report), Path(output))
