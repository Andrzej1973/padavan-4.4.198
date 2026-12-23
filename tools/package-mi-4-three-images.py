#!/usr/bin/env python3
"""Package audited Xiaomi R4 profiles from one CI source revision."""
import argparse
import hashlib
import json
import re
import runpy
import subprocess
import tempfile
import time
from pathlib import Path
from zipfile import ZipFile

PINNED_INPUTS = {
    "sdk_sha": "c25283e915a2a00a763774dd255b14aff997285e",
    "package_donor_sha": "d2c5846299949c57a4e867284069900b561dd2a4",
    "toolchain_sha256": "96aef96e44acadb0e84a11acdbd164f4a5b2f3803310a70431642d31f2850b1f",
}
PROFILES = ("Standard", "SQM", "IoT")
BASE = "1dad304e7511953940d905499c555c296843368b"
VERIFY_IMAGE = runpy.run_path(str(Path(__file__).with_name("verify-r4-image.py")))["verify"]
NOTICE = "Не тестувалося на залізі"
NOT_TESTED = "NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE"


def read_config(path, expected):
    lines = path.read_text().splitlines()
    for key, value in expected.items():
        enabled = [line for line in lines if line.startswith(f"{key}=")]
        if (value == "n" and enabled in ([], [f"{key}=n"])) or enabled == [f"{key}={value}"]:
            continue
        raise ValueError(f"{path}: unexpected {key}")


def profile_files(folder, profile, revision):
    # upload-artifact preserves the shared evidence/firmware-image parent from
    # the caller's path list. Read the verified image payload inside it.
    if (folder / "firmware-image").is_dir():
        folder = folder / "firmware-image"
    image, = folder.glob("MI-4_*.trx")
    image_report = json.loads((folder / "image.json").read_text())
    inputs = json.loads((folder / "build-inputs.json").read_text())
    actual = VERIFY_IMAGE(image)
    if any(image_report.get(key) != actual[key] for key in ("model", "sha256", "bytes", "rootfs_offset")):
        raise ValueError(f"{profile}: image differs from its audit report")
    if image_report.get("romfs_entries_verified", 0) <= 0:
        raise ValueError(f"{profile}: extracted ROMFS audit is missing")
    if (inputs.get("source_sha"), inputs.get("base_sha"), inputs.get("profile"), inputs.get("image_sha256")) != (
        revision, BASE, profile, actual["sha256"]
    ):
        raise ValueError(f"{profile}: build provenance does not match the bundle")
    for name, digest in PINNED_INPUTS.items():
        if inputs.get(name) != digest:
            raise ValueError(f"{profile}: unexpected or missing {name}")
    service_versions_path = folder / "shared-service-versions.json"
    service_versions = json.loads(service_versions_path.read_text(encoding="utf-8"))
    if service_versions.get("board") != "MI-4" or service_versions.get("success") is not True:
        raise ValueError(f"{profile}: shared service version gate did not pass for MI-4")
    firmware = folder / "firmware.effective.config"
    kernel = folder / "kernel.effective.config"
    for label, config in (("firmware", firmware), ("kernel", kernel)):
        if inputs.get(f"{label}_config_sha256") != hashlib.sha256(config.read_bytes()).hexdigest():
            raise ValueError(f"{profile}: {label} config does not match the build inputs")
    read_config(firmware, {
        "CONFIG_FIRMWARE_PRODUCT_ID": '"MI-4"',
        "CONFIG_FIRMWARE_INCLUDE_SQM": "y" if profile == "SQM" else "n",
        "CONFIG_FIRMWARE_INCLUDE_WR_BAND_STEERING": "y",
    })
    read_config(kernel, {
        "CONFIG_RALINK_BUILTIN_DTB_NAME": '"mi-4"',
        "CONFIG_MT7603E_BAND_STEERING_7603": "y",
        "CONFIG_RT_BAND_STEERING": "y",
        "CONFIG_MTD_NAND_MTK": "y",
        "CONFIG_NET_SCH_CAKE": "m" if profile == "SQM" else "n",
    })
    steering = json.loads((folder / "steering-closure.json").read_text())
    required_executables = {
        "candidate:usr/sbin/wr-band-steering",
        "candidate:usr/sbin/wr-band-steering-ctl",
    }
    if (steering.get("production_installed") is not True
            or steering.get("dependency_closure_verified") is not True
            or steering.get("errors")
            or not required_executables.issubset(steering.get("elf_files", {}))):
        raise ValueError(f"{profile}: Band Steering executables are absent or their image closure was not verified")
    wnm = json.loads((folder / "wifi-5g-wnm-image.json").read_text())
    if wnm.get("model") != "MI-4" or wnm.get("success") is not True:
        raise ValueError(f"{profile}: R4 5 GHz WNM audit is missing")
    if profile != "Standard":
        feature = json.loads((folder / "profile-audit.json").read_text())
        if (feature.get("model"), feature.get("profile"), feature.get("image_sha256"), feature.get("success")) != (
            "MI-4", profile, actual["sha256"], True
        ):
            raise ValueError(f"{profile}: required profile feature audit is missing")
    guide = folder / "Інструкція.md"
    if NOTICE not in guide.read_text(encoding="utf-8"):
        raise ValueError(f"{profile}: instruction is missing the hardware testing label")
    files = {
        f"Xiaomi-R4-4.4.198-{profile}-{revision[:8]}.trx": image,
        "firmware.config": firmware,
        "kernel.config": kernel,
        guide.name: guide,
        "shared-service-versions.json": service_versions_path,
    }
    if profile == "IoT":
        for language in ("UK", "EN"):
            guide = Path(__file__).resolve().parents[1] / "docs" / f"MI-4-RA2-USER-GUIDE-{language}.md"
            label = NOTICE if language == "UK" else "Not tested on hardware"
            if label not in guide.read_text(encoding="utf-8"):
                raise ValueError(f"IoT: hardware testing label missing from {language} guide")
            files[f"RA2-{language}.md"] = guide
    return files, actual["sha256"]


def package(root, output, revision):
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("Expected the complete build source Git SHA")
    audited = {profile: profile_files(root / profile, profile, revision) for profile in PROFILES}
    if len({digest for _, digest in audited.values()}) != len(PROFILES):
        raise ValueError("Each R4 profile must have a distinct verified image")
    with tempfile.TemporaryDirectory(prefix=".r4-bundle-", dir=output.parent) as temp:
        staging = Path(temp) / "bundle.zip"
        files = {}
        checksums = []
        for profile, (members, digest) in audited.items():
            for name, path in members.items():
                target = f"{profile}/{name}"
                files[target] = path.read_bytes()
                if name.endswith(".trx"):
                    checksums.append(f"{digest}  {target}")
        files["SHA256SUMS"] = ("\n".join(checksums) + "\n").encode()
        files["README.md"] = (
            f"# Xiaomi Mi Router 4 (R4)\n\n**{NOT_TESTED}**\n\nBuild revision `{revision}`.\n"
        ).encode()
        release_packer = Path(__file__).with_name("package-wr1200js-release.py")
        epoch = int(subprocess.check_output(
            ["git", "-C", str(release_packer.parent.parent), "show", "-s", "--format=%ct", revision],
            text=True,
        ))
        runpy.run_path(str(release_packer))["write_release_zip"](staging, files, files, time.gmtime(epoch)[:6])
        with ZipFile(staging) as archive:
            if archive.testzip() is not None:
                raise ValueError("ZIP CRC validation failed")
        output.hardlink_to(staging)
    return {profile: digest for profile, (_, digest) in audited.items()}


def release_metadata(output, revision, checksums, build_number):
    if not re.fullmatch(r"[1-9][0-9]{0,5}", str(build_number)):
        raise ValueError("Expected a numeric firmware build number")
    with output.open("rb") as stream:
        archive_sha = hashlib.file_digest(stream, "sha256").hexdigest()
    notes = [
        f"# Xiaomi Mi Router 4 (R4) Padavan Classic build {build_number}",
        "",
        f"**{NOT_TESTED}**",
        "",
        f"Build revision {revision}. Base profile WR1200JS Classic build 39.",
        "Toolchain release toolchain-source-ssp-v1.",
        f"Toolchain archive SHA-256 {PINNED_INPUTS['toolchain_sha256']}.",
        f"Changes compared with [R4 build #102](https://github.com/Andrzej1973/padavan-4.4.198/compare/xiaomi-r4-classic-build102...{revision}).",
        "- Rebuilt all three profiles with toolchain-source-ssp-v1.",
        "- Updated OpenSSL to 3.5.10, curl to 8.24.0 with QUIC, the HTTP/3 libraries, PCRE2 10.50, Inadyn 2.13.0, Dropbear 2026.95 and tcpdump 4.99.7.",
        "- Kept DoH linked to the stack-protection runtime from the new compiler and uClibc.",
        "- Restored both Band Steering executables to every profile image.",
        "- Verified both Band Steering radio selectors, service binaries and their dependency closure inside each final image.",
        "- Required the 5 GHz MT7612E 802.11v WNM handler, Classic control and factory-off state in each final image.",
        "- Included the final-ROMFS shared-service version report in each profile folder.",
        "- Omitted USB/IP, USB printing and other USB-dependent functions because MI-4 has no USB port; supported services are checked against the WR1200JS baseline.",
        "",
        "- **Standard** provides main and guest Wi-Fi.",
        "- **SQM** includes CAKE with the factory state OFF.",
        "- **IoT** provides the isolated 2.4 GHz ra2 network, with Ukrainian and English guides.",
        "- Band Steering is included in both radio drivers, the service and Classic WebUI.",
        "",
        f"ZIP SHA-256 {archive_sha}.",
        "",
        *(f"- {profile} TRX SHA-256 {digest}." for profile, digest in checksums.items()),
    ]
    metadata = {
        "revision": revision, "archive": output.name, "archive_sha256": archive_sha,
        "trx_sha256": checksums, "prerelease": True, "hardware_tested": False,
        "build": str(build_number),
        "tag": f"xiaomi-r4-classic-build{build_number}",
        "toolchain_release": "toolchain-source-ssp-v1",
        "toolchain_archive_sha256": PINNED_INPUTS["toolchain_sha256"],
        "title": f"Xiaomi Mi Router 4 (R4) Padavan Classic build {build_number} ({NOT_TESTED})",
    }
    return "\n".join(notes) + "\n", metadata


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("staging", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("revision")
    parser.add_argument("--release-directory", type=Path)
    parser.add_argument("--build-number", default="103")
    args = parser.parse_args()
    try:
        checksums = package(args.staging, args.output, args.revision)
        if args.release_directory:
            notes, metadata = release_metadata(args.output, args.revision, checksums, args.build_number)
            args.release_directory.mkdir(exist_ok=False)
            (args.release_directory / "release-notes.md").write_text(notes, encoding="utf-8")
            (args.release_directory / "release.json").write_text(
                json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
            )
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(f"FAIL: {error}") from error
