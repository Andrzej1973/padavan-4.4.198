#!/usr/bin/env python3
"""Build the Xiaomi Mi Mini (R1CM) release ZIP and release notes from a CI build.

Layout: MiMini/ with Xiaomi-MiMini-R1CM-Padavan-4.4.198-build<N>.trx, the
matching .config and Інструкція.md, plus SHA256SUMS. The release is marked as
not tested on a physical router until a device acceptance is recorded.

Usage: package-mi-mini-release.py TRX TRX_SHA256_FILE CONFIG BUILD REVISION OUTPUT_DIR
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
WARNING = ("> **Не перевірено на фізичному роутері.** Образ пройшов лише збірку й автоматичні "
           "перевірки CI. **NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE.** "
           "Прошивайте лише тоді, коли маєте спосіб відновити роутер без робочої "
           "прошивки, наприклад SPI-програматор або UART.")
FEATURES = """- **Classic WebUI**, мови українська, англійська й російська.
- **Режими:** роутер, кабельна точка доступу, репітер 2,4 ↔ 5 ГГц. Діапазон підключення репітера вибирається вручну або автоматично, з пріоритетом 5 чи 2,4 ГГц. WAN можна призначити на будь-який фізичний порт.
- **5 ГГц (MT7612E):** 802.11k/v/r. Перемикачі «802.11KV» і «802.11R» на сторінці 5 ГГц, заводський стан — вимкнено.
- **2,4 ГГц (MT7620A):** без 802.11k/v/r, бо драйвер їх не підтримує.
- **Band Steering, як на WR1200JS:** одна служба для обох діапазонів. Драйвер 2,4 ГГц отримав код Band Steering драйвера MT7612E, тож обидва радіо працюють за одним протоколом. Перемикач на сторінці 2,4 ГГц, заводський стан — вимкнено. Потрібні однакові SSID і захист в обох діапазонах.
- **Друк:** USB-принтер через RAW (p910nd, порт 9100) і LPR, лише з LAN. На сторінці принтера є список мережевих принтерів у LAN. NTFS-3G.
- **USB/IP, як на WR1200JS:** спільний доступ до USB-пристрою, зокрема принтера чи МФУ, для комп'ютера в LAN. Заводський стан — вимкнено. Керування й список пристроїв на сторінці принтера.
- **VPN, як на WR1200JS:** WireGuard і AmneziaWG (клієнт і сервер), окремий сервер WG2, збережені профілі клієнтів, експорт у файл або QR-код. PPTP і L2TP вилучено.
- **Служби:** SSH (Dropbear), HTTPS, IPSet, curl.
"""


def package(trx_path, sha_path, config_path, build, revision, toolchain_path, output_dir):
    if not re.fullmatch(r"[0-9a-f]{40}", revision) or not re.fullmatch(r"[0-9]+", build):
        raise ValueError("Expected the full source revision and a numeric build")
    trx = trx_path.read_bytes()
    digest = hashlib.sha256(trx).hexdigest()
    if sha_path.read_text().split()[0] != digest:
        raise ValueError("TRX differs from the CI checksum")
    toolchain_fields = toolchain_path.read_text(encoding="ascii").split()
    if toolchain_fields != [TOOLCHAIN_SHA256, TOOLCHAIN_ARCHIVE]:
        raise ValueError("Mi Mini firmware was not built with the pinned SSP toolchain")
    if not 64 <= len(trx) <= FIRMWARE_LIMIT or trx[36:44] != b"MI-MINI\0":
        raise ValueError("TRX is not a Mi Mini image within the Padavan Firmware partition")
    base = f"Xiaomi-MiMini-R1CM-Padavan-4.4.198-build{build}"
    run = f"{REPO_URL}/commit/{revision}"
    guide = f"""# Xiaomi Mi WiFi Mini (R1CM) — Padavan 4.4.198, збірка №{build}

{WARNING}

Ревізія: `{revision}`. [Коміт]({run})

SHA-256 файлу `{base}.trx`: `{digest}`.
Розмір: {len(trx)} байтів. Він вміщується в розділ Firmware розмітки Padavan для R1CM (до 0xF70000).

## Склад

{FEATURES}
## Changes compared with build #92

This package is rebuilt with the pinned toolchain-source-ssp-v1 compiler. It records the toolchain archive SHA-256 alongside the firmware and build configuration. The Classic profiles and services remain as listed above. Hardware operation is still unverified.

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
    output_dir.mkdir(parents=True, exist_ok=True)
    archive_path = output_dir / f"{base}-untested.zip"
    with zipfile.ZipFile(archive_path, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in files.items():
            entry = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, data)
    archive_sha = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    notes = f"""## Xiaomi Mi WiFi Mini (R1CM) — Padavan 4.4.198, збірка №{build}

{WARNING}

У ZIP є папка **MiMini** з прошивкою `.trx`, конфігурацією збірки `.config` та інструкцією, а також `SHA256SUMS`.

- SHA-256 TRX: `{digest}`, розмір {len(trx)} байтів.
- SHA-256 зовнішнього ZIP: `{archive_sha}`.
- Ревізія: `{revision}`.
- Архів toolchain-source-ssp-v1 має SHA-256 {TOOLCHAIN_SHA256}.

### Склад

{FEATURES}"""
    (output_dir / "release-notes.md").write_text(notes, encoding="utf-8")
    (output_dir / "release.json").write_text(json.dumps({
        "build": build, "revision": revision, "archive": archive_path.name, "archive_sha256": archive_sha,
        "trx_sha256": digest, "tag": f"mi-mini-r1cm-build{build}",
        "toolchain_release": "toolchain-source-ssp-v1", "toolchain_archive_sha256": TOOLCHAIN_SHA256,
        "title": f"Xiaomi Mi WiFi Mini (R1CM) Padavan 4.4.198 — build #{build} (NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE)",
        "prerelease": True,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{archive_path.name} {archive_sha}")
    return archive_path


if __name__ == "__main__":
    if len(sys.argv) != 8:
        raise SystemExit(__doc__)
    trx, sha, config, build, revision, toolchain, output = sys.argv[1:]
    package(Path(trx), Path(sha), Path(config), build, revision, Path(toolchain), Path(output))
