#!/usr/bin/env python3
"""Build the published WR1200JS release ZIP and its release notes from CI artifacts.

Layout (as in the published build37 release):
  Standard/, SQM/, IoT/  each with WR1200JS-Classic-<Profile>-4.4.302-build<N>.trx,
                         the matching .config and Інструкція.md
  IoT/                   also the ra2 guides in Ukrainian and English
  SHA256SUMS             checksums of all ZIP payload files

Usage: package-wr1200js-release.py STAGING OUTPUT_DIR REVISION
STAGING holds the padavan-linux-4.4.198-wr1200js-{standard,sqm} artifacts and the
IoT TRX artifact in STAGING/iot, as in the three-image workflow.
"""
import hashlib
import json
import re
import runpy
import sys
import tarfile
import time
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
REPO_URL = "https://github.com/Andrzej1973/padavan-classic-builder"
TOOLCHAIN_RELEASE = "toolchain-source-ssp-v1"
TOOLCHAIN_SHA256 = "96aef96e44acadb0e84a11acdbd164f4a5b2f3803310a70431642d31f2850b1f"
TOOLCHAIN_REVISION = "b029270fd2c2e0eb00b770d34b4237ab76037cc4"
PROFILES = ("Standard", "SQM", "IoT")
KERNEL = "4.4.302"
# Revision of the published build 55 ZIP; its tag names an older one.
PREVIOUS = "c57390cd7ebfd5ed16f1b757cb25526b19d084d2"
HEADER = """# WR1200JS Classic {profile}

Збірка №{build} на базі №1704. Ревізія: {revision}.

1. Переконайтеся, що модель роутера — YOUHUA WR1200JS.
2. Збережіть резервну копію налаштувань. Для оновлення з Padavan відкрийте
   **Адміністрування → Оновлення мікропрограми** та виберіть `{trx}`.
3. Дочекайтеся завершення оновлення та перезавантаження роутера.

SHA-256 файлу TRX: `{sha256}`.

Файл `.config` містить параметри збірки прошивки. Для IoT він описує базовий
образ без CAKE/SQM. Ізольована ra2 додається окремим етапом збірки IoT.

[Перше встановлення та відновлення]({repo}/blob/main/docs/BUILD-SYSTEM.md#install-wr1200js)

"""
IOT_LINKS = "\n\n\n[IoT українською](WR1200JS-RA2-USER-GUIDE-UK.md) · [IoT in English](WR1200JS-RA2-USER-GUIDE-EN.md)\n"


RELEASE_TAG_PREFIX = "wr1200js-classic-build"


def one(folder, name):
    found = list(folder.rglob(name))
    if len(found) != 1:
        raise ValueError(f"Expected exactly one {name} in {folder}; found {len(found)}")
    return found[0]


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def verify_kernel(data, profile):
    # The image header keeps the low byte of each version number and the 9 of 4.4.302.9.
    if data[32:36] != bytes([int(part) & 255 for part in KERNEL.split(".")] + [9]):
        raise ValueError(f"{profile}: the image was not built with Linux {KERNEL}")


def verify_toolchain(folder, inputs, profile):
    receipt = one(folder, "toolchain-sha256.txt").read_bytes()
    fields = receipt.decode("ascii").split()
    loader = one(folder, "toolchain-loader-revision.txt").read_text(encoding="ascii").strip()
    if (len(fields) != 2 or fields[0] != TOOLCHAIN_SHA256
            or fields[1] != "mipsel-linux-uclibc-source-candidate.tar.xz"
            or loader != TOOLCHAIN_REVISION
            or inputs.get("toolchain_variant") != "ssp"
            or inputs.get("toolchain_archive_sha256") != TOOLCHAIN_SHA256
            or inputs.get("toolchain_generator_revision") != TOOLCHAIN_REVISION):
        raise ValueError(f"{profile}: firmware was not built with the pinned SSP toolchain")
    return receipt


def collect(staging, revision, profiles=PROFILES):
    """Return per-profile TRX bytes, .config bytes and setup text, all verified."""
    builds, epochs, result = set(), set(), {}
    for profile, sqm in (("Standard", "excluded"), ("SQM", "profile")):
        if profile not in profiles:
            continue
        folder = staging / f"padavan-linux-4.4.198-wr1200js-{profile.lower()}"
        image = one(folder, "*.trx")
        data = image.read_bytes()
        report = json.loads(one(folder, "firmware-image-checks.json").read_text(encoding="utf-8"))
        inputs_path = one(folder, "wr1200js-build-inputs.json")
        inputs = json.loads(inputs_path.read_text(encoding="utf-8"))
        services_path = one(folder, "shared-service-versions.json")
        services = json.loads(services_path.read_text(encoding="utf-8"))
        if services.get("board") != "WR1200JS" or services.get("success") is not True:
            raise ValueError(f"{profile}: shared service version gate did not pass for WR1200JS")
        if (sha256(data), len(data)) != (report["sha256"], report["bytes"]):
            raise ValueError(f"{profile}: TRX differs from the CI verification report")
        verify_kernel(data, profile)
        if (inputs["source_sha"], inputs["image_sha256"], inputs["sqm_profile"]) != (revision, sha256(data), sqm):
            raise ValueError(f"{profile}: build inputs differ from the revision, TRX or SQM profile")
        toolchain_receipt = verify_toolchain(folder, inputs, profile)
        builds.add(str(inputs["firmware_build_number"]))
        epochs.add(int(inputs["squashfs_created_epoch"]))
        result[profile] = {"trx": data, "config": one(folder, "firmware-effective.config").read_bytes(),
                           "setup": one(folder, "SETUP_WR1200JS.md").read_text(encoding="utf-8"),
                           "build_inputs": inputs_path.read_bytes(), "toolchain_receipt": toolchain_receipt,
                           "service_versions": services_path.read_bytes()}
    if "IoT" in profiles:
        iot = staging / "iot"
        image = one(iot, "*.trx")
        data = image.read_bytes()
        report = json.loads(one(iot, "isolated-image-verification.json").read_text(encoding="utf-8"))
        if (sha256(data), len(data), report["source_revision"]) != (report["sha256"], report["bytes"], revision):
            raise ValueError("IoT: TRX differs from the CI verification report or revision")
        verify_kernel(data, "IoT")
        iot_inputs_path = one(iot, "wr1200js-build-inputs.json")
        iot_inputs = json.loads(iot_inputs_path.read_text(encoding="utf-8"))
        iot_services_path = one(iot, "shared-service-versions.json")
        iot_services = json.loads(iot_services_path.read_text(encoding="utf-8"))
        if iot_services.get("board") != "WR1200JS" or iot_services.get("success") is not True:
            raise ValueError("IoT: shared service version gate did not pass for WR1200JS")
        # The build inputs describe the base image; the isolated TRX was checked above.
        iot_base = json.loads(one(iot, "firmware-image-checks.json").read_text(encoding="utf-8"))
        if (iot_inputs.get("source_sha"), iot_inputs.get("image_sha256"), iot_inputs.get("sqm_profile")) != (
            revision, iot_base["sha256"], "excluded"
        ):
            raise ValueError("IoT: build inputs differ from the revision, base image or SQM profile")
        builds.add(str(iot_inputs["firmware_build_number"]))
        epochs.add(int(iot_inputs["squashfs_created_epoch"]))
        iot_receipt = verify_toolchain(iot, iot_inputs, "IoT")
        # The IoT image is the Standard base plus the isolated ra2 stage.
        base = result.get("Standard")
        config = base["config"] if base else one(iot, "firmware-effective.config").read_bytes()
        setup = base["setup"] if base else one(iot, "SETUP_WR1200JS.md").read_text(encoding="utf-8")
        result["IoT"] = {"trx": data, "config": config, "setup": setup,
                         "build_inputs": iot_inputs_path.read_bytes(), "toolchain_receipt": iot_receipt,
                         "service_versions": iot_services_path.read_bytes()}
    if len(builds) != 1 or not re.fullmatch(r"[0-9]+", next(iter(builds))):
        raise ValueError(f"Standard and SQM must share one build number; found {sorted(builds)}")
    # One reproducible timestamp for every archive entry.
    return next(iter(builds)), min(epochs), result


def verify_zip_notices(archive_path, files):
    expected = {name: data for name, data in files.items() if name.startswith("Notices/")}
    with zipfile.ZipFile(archive_path) as archive:
        actual = [name for name in archive.namelist() if name.startswith("Notices/")]
        if sorted(actual) != sorted(expected):
            raise ValueError(f"{archive_path}: missing, extra or duplicate ZIP notice")
        for name, data in expected.items():
            if archive.read(name) != data:
                raise ValueError(f"{archive_path}: ZIP notice bytes differ for {name}")


def write_release_zip(archive_path, files, order, stamp):
    with zipfile.ZipFile(archive_path, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name in order:
            entry = zipfile.ZipInfo(name, date_time=stamp)
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, files[name])
    try:
        verify_zip_notices(archive_path, files)
    except (ValueError, zipfile.BadZipFile):
        archive_path.unlink()
        raise


def dependency_notices(root, reports):
    records = json.loads((root / ".internal/firmware/dependencies/sources.lock.json").read_text(encoding="utf-8"))["sources"]
    notices = {}
    for service, version, archive_name, members in (
        ("curl", "8.24.0", "curl-8.24.0.tar.xz",
         {"curl-8.24.0/COPYING": "curl-8.24.0-COPYING"}),
        ("dropbear", "2026.95", "dropbear-2026.95.tar.bz2",
         {"dropbear-2026.95/LICENSE": "dropbear-2026.95-LICENSE",
          "dropbear-2026.95/libtomcrypt/LICENSE": "dropbear-2026.95-libtomcrypt-LICENSE",
          "dropbear-2026.95/libtommath/LICENSE": "dropbear-2026.95-libtommath-LICENSE"}),
        ("inadyn", "2.13.0", "inadyn-2.13.0.tar.xz",
         {"inadyn-2.13.0/COPYING": "inadyn-2.13.0-COPYING"}),
        ("c-ares", "1.34.9", "c-ares-1.34.9.tar.gz",
         {"c-ares-1.34.9/LICENSE.md": "c-ares-1.34.9-LICENSE.md"}),
        ("ntfs-3g", "2026.11.30", "ntfs-3g_ntfsprogs-2026.11.30.tgz",
         {"ntfs-3g-2026.11.30/COPYING": "ntfs-3g-2026.11.30-COPYING",
          "ntfs-3g-2026.11.30/COPYING.LIB": "ntfs-3g-2026.11.30-COPYING.LIB"}),
        ("tcpdump", "4.99.7", "tcpdump-4.99.7.tar.gz",
         {"tcpdump-4.99.7/LICENSE": "tcpdump-4.99.7-LICENSE"}),
        ("miniupnpd", "2.3.14", "miniupnpd-2.3.14.tar.gz",
         {"miniupnpd-2.3.14/LICENSE": "miniupnpd-2.3.14-LICENSE"}),
        ("pcre2", "10.50", "pcre2-10.50.tar.bz2",
         {"pcre2-10.50/LICENCE.md": "pcre2-10.50-LICENCE.md"}),
        ("openssl", "3.5.10", "openssl-3.5.10.tar.gz",
         {"openssl-3.5.10/LICENSE.txt": "openssl-3.5.10-LICENSE.txt",
          "openssl-3.5.10/external/perl/Text-Template-1.56/LICENSE": "openssl-3.5.10-Text-Template-LICENSE"}),
    ):
        entries = []
        for report in reports:
            entry = report["services"].get(service)
            if entry is None:
                features = report.get("features", {})
                if service == "pcre2" and not features.get("pcre2", features.get("dnsmasq_regex")):
                    continue
                raise ValueError(f"Firmware report does not identify {service}")
            if service == "pcre2" and report.get("features", {}).get("dnsmasq_regex") and not entry["enabled"]:
                raise ValueError("Firmware report enables DNSMasq regex without PCRE2")
            entries.append(entry)
        if not any(entry["enabled"] for entry in entries):
            continue
        if any(entry["enabled"] and entry["expected_version"] != version for entry in entries):
            raise ValueError(f"No matching distribution notice for {service} version")
        archive_path = f".internal/firmware/dependencies/sources/archives/{archive_name}"
        record, = (record for record in records if record.get("repository_archive") == archive_path)
        archive = root / archive_path
        if sha256(archive.read_bytes()) != record["sha256"]:
            raise ValueError(f"Distribution notice source checksum differs for {archive_name}")
        with tarfile.open(archive, "r:*") as source:
            for member, name in members.items():
                if not source.getmember(member).isfile():
                    raise ValueError(f"Distribution notice is not a regular file: {member}")
                with source.extractfile(member) as stream:
                    notices[name] = stream.read()
                if not notices[name].strip():
                    raise ValueError(f"Distribution notice is empty: {member}")
    return notices


def checksum_manifest(files):
    return "".join(f"{sha256(data)}  {name}\n" for name, data in sorted(files.items())).encode()


def package(staging, output_dir, revision, profile="All"):
    if profile != "All" and profile not in PROFILES:
        raise ValueError(f"Unknown WR1200JS profile: {profile}")
    profiles = PROFILES if profile == "All" else (profile,)
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Expected the full source revision")
    build, epoch, images = collect(staging, revision, profiles)
    stamp = time.gmtime(epoch)[:6]
    files, trx_sha256 = {}, {}
    for profile in profiles:
        base = f"WR1200JS-Classic-{profile}-{KERNEL}-build{build}"
        image = images[profile]
        digest = sha256(image["trx"])
        files[f"{profile}/{base}.config"] = image["config"]
        files[f"{profile}/{base}.trx"] = image["trx"]
        files[f"{profile}/wr1200js-build-inputs.json"] = image["build_inputs"]
        files[f"{profile}/toolchain-sha256.txt"] = image["toolchain_receipt"]
        files[f"{profile}/shared-service-versions.json"] = image["service_versions"]
        text = HEADER.format(profile=profile, build=build, revision=revision, trx=f"{base}.trx",
                             sha256=digest, repo=REPO_URL) + image["setup"]
        if profile == "IoT":
            for lang in ("EN", "UK"):
                guide = REPO / "docs" / f"WR1200JS-RA2-USER-GUIDE-{lang}.md"
                files[f"IoT/{guide.name}"] = guide.read_bytes()
            text = text.rstrip("\n") + IOT_LINKS
        files[f"{profile}/Інструкція.md"] = text.encode("utf-8")
        trx_sha256[profile] = digest
    expected_notices = runpy.run_path(str(Path(__file__).with_name("wr1200js-notices.py")))["expected_notices"]
    collected_notices = []
    for profile in profiles if profiles != PROFILES else ("Standard", "SQM"):
        folder = (staging / "iot" / "distribution-notices" if profile == "IoT"
                  else staging / f"padavan-linux-4.4.198-wr1200js-{profile.lower()}")
        notices = one(folder, "wr1200js-component-notices.txt").parent
        payload = {}
        for name, digest in expected_notices(notices).items():
            data = (notices / name).read_bytes()
            if sha256(data) != digest:
                raise ValueError(f"{profile}: distribution notice checksum differs for {name}")
            payload[name] = data
        collected_notices.append(payload)
    if any(payload != collected_notices[0] for payload in collected_notices[1:]):
        raise ValueError("Standard and SQM distribution notices differ")
    for name, data in collected_notices[0].items():
        files[f"Notices/{name}"] = data
    reports = [json.loads(data) for name, data in files.items()
               if name.endswith("/shared-service-versions.json")]
    for name, data in dependency_notices(Path(__file__).resolve().parents[1], reports).items():
        files[f"Notices/{name}"] = data

    files["SHA256SUMS"] = checksum_manifest(files)

    output_dir.mkdir(parents=True, exist_ok=True)
    archive_path = output_dir / f"WR1200JS-Classic-{KERNEL}-build{build}.zip"
    order = [name for profile in profiles for name in sorted(files) if name.startswith(profile + "/")]
    write_release_zip(archive_path, files, order + sorted(name for name in files if name.startswith("Notices/")) + ["SHA256SUMS"], stamp)
    archive_sha = sha256(archive_path.read_bytes())

    notes = f"""## WR1200JS Padavan Classic — build #{build}

**NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE**

This package was rebuilt from revision `{revision}` with toolchain `{TOOLCHAIN_RELEASE}`.
Toolchain archive SHA-256: `{TOOLCHAIN_SHA256}`.

### Changes since build #55

- Linux kernel updated from 4.4.198 (2019) to 4.4.302 (February 2022), the last 4.4 release of kernel.org, with its bug and security fixes. The MediaTek Wi-Fi and Ethernet drivers and all services are the same as in build #55.
- The build checks that every kernel module matches the new kernel. No image with this kernel has been started on a router. Build #55 with the older kernel stays available if this one causes problems.

[Source changes]({REPO_URL}/compare/{PREVIOUS}...{revision}) · [Merged kernel conflicts]({REPO_URL}/blob/{revision}/.internal/firmware/overlay/padavan-4.4/ports/linux-4.4.302/README.md)

### Contents

- USB port with FAT, exFAT, ext4 and FUSE; main and guest Wi-Fi; 5 GHz 802.11v; CAKE starts switched off; isolated ra2 in the IoT profile.
- MiniUPnPd 2.3.14: port mapping has not been tried on a router.

The ZIP contains these profile folders: {", ".join(profiles)}. Each folder includes the profile-named `.trx` image, its build `.config`, build-input report, toolchain receipt and instructions. The IoT folder includes Ukrainian and English ra2 guides. `SHA256SUMS` covers every ZIP payload file. Outer ZIP SHA-256: `{archive_sha}`.

| Profile | TRX SHA-256 |
|---|---|
""" + "".join(f"| {profile} | `{digest}` |\n" for profile, digest in trx_sha256.items())
    (output_dir / "release-notes.md").write_text(notes, encoding="utf-8")
    (output_dir / "release.json").write_text(json.dumps({
        "build": build, "revision": revision, "archive": archive_path.name, "archive_sha256": archive_sha,
        "tag": f"{RELEASE_TAG_PREFIX}{build}",
        "title": f"WR1200JS Padavan Classic — build #{build} (NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE)",
        "prerelease": False,
        "hardware_tested": False,
        "trx_sha256": trx_sha256,
        "toolchain_release": TOOLCHAIN_RELEASE,
        "toolchain_archive_sha256": TOOLCHAIN_SHA256,
        "toolchain_generator_revision": TOOLCHAIN_REVISION,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{archive_path.name} {archive_sha}")
    return archive_path


if __name__ == "__main__":
    if len(sys.argv) not in (4, 5):
        raise SystemExit(__doc__)
    package(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], *sys.argv[4:])
