#!/usr/bin/env python3
"""Exercise the Builder packaging contract without compiling firmware."""
import hashlib
import json
from pathlib import Path
import runpy
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
PACK = runpy.run_path(str(ROOT / "builder/commands/package.py"))["package"]
REVISION = "a" * 40


def digest(data):
    return hashlib.sha256(data).hexdigest()


with tempfile.TemporaryDirectory() as directory:
    staging = Path(directory)
    source = staging / "recipe.zip"
    effective_config = b"CONFIG_FIRMWARE_INCLUDE_SQM=y"
    requested_config = (
        b"CONFIG_FIRMWARE_INCLUDE_IPERF3=n\\n"
        b"CONFIG_FIRMWARE_INCLUDE_SQM=y\\n"
    )
    requested_sha = digest(requested_config)
    effective_sha = digest(effective_config)
    config_validation = {
        "schema": 1, "status": "validated", "product": "FIXTURE",
        "source_sha": REVISION, "profile": "SQM",
        "requested_config_sha256": requested_sha, "override_file": None,
        "overrides": [{"selector": "CONFIG_FIRMWARE_INCLUDE_IPERF3", "value": "n"}],
    }
    config_checks = {
        "product": "FIXTURE", "passed": True,
        "requested_config_sha256": requested_sha,
        "effective_config_sha256": effective_sha,
    }
    target_busybox_audit = {
        "success": True, "image_identity": {"model": "FIXTURE"},
        "checks": {"manual_config_propagation": True},
    }
    payload = {
        "Standard/a.trx": b"standard", "SQM/b.trx": b"sqm",
        "SQM/b.config": effective_config,
        "SQM/kernel.effective.config": b"CONFIG_NET=y",
        "SQM/image.json": b"{}",
        "SQM/firmware-requested.config": requested_config,
        "SQM/firmware-config-validation.json": json.dumps(config_validation).encode(),
        "SQM/firmware-config-checks.json": json.dumps(config_checks).encode(),
        "SQM/target-busybox-audit.json": json.dumps(target_busybox_audit).encode(),
        "Instructions.md": b"Install guide",
        "Notices/example-LICENSE.txt": b"Notice",
    }

    def write_recipe(files, checksum_names):
        with zipfile.ZipFile(source, "w") as archive:
            for name, data in files.items():
                archive.writestr(name, data)
            archive.writestr("SHA256SUMS", "".join(
                f"{digest(files[name])}  {name}\n" for name in checksum_names
            ))

    write_recipe(payload, payload)
    receipt = {
        "archive": source.name, "archive_sha256": digest(source.read_bytes()),
        "revision": REVISION, "build": "1", "tag": "fixture-classic-build1", "toolchain_release": "fixture",
        "toolchain_archive_sha256": "b" * 64,
        "trx_sha256": {"Standard": digest(b"standard"), "SQM": digest(b"sqm")},
    }
    receipt_path = staging / "release.json"
    receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
    selection = {"profile": "SQM", "profiles": ["Standard", "SQM"],
                 "product": "FIXTURE", "model": "Fixture router",
                 "release_tag_prefix": "fixture-classic-build"}
    output = staging / "output"
    PACK(staging, output, selection, REVISION)
    with zipfile.ZipFile(next(output.glob("*.zip"))) as archive:
        assert set(json.loads((output / "verification/manifest.json").read_text())["images"]) == {"SQM"}
        assert set(archive.namelist()) == {
            "SQM/b.trx", "SQM/b.config", "Instructions.md", "Notices/example-LICENSE.txt",
        }
        assert archive.read("SQM/b.config") == payload["SQM/b.config"]
        assert archive.read("Notices/example-LICENSE.txt")
        assert "SQM/kernel.effective.config" not in archive.namelist()
        assert "SQM/image.json" not in archive.namelist()
        selected = json.loads((output / "verification/manifest.json").read_text())["images"]["SQM"]
        assert selected["config"] == "SQM/b.config"
        assert selected["config_sha256"] == digest(payload["SQM/b.config"])
        for line in (output / "verification/SHA256SUMS").read_text().splitlines():
            checksum, name = line.split(None, 1)
            assert digest(archive.read(name)) == checksum

    for changes in ({"revision": "c" * 40}, {"archive_sha256": "d" * 64},
                    {"trx_sha256": {"SQM": "e" * 64}},
                    {"tag": "different-board-classic-build1"}, {"build": "../1"}):
        receipt_path.write_text(json.dumps(receipt | changes), encoding="utf-8")
        try:
            PACK(staging, staging / "rejected", selection, REVISION)
        except ValueError:
            assert not (staging / "rejected").exists()
        else:
            raise AssertionError(f"Accepted invalid receipt: {changes}")

    for files, names in (
        (payload, ["Standard/a.trx"]),
        (payload, [name for name in payload if name != "SQM/b.config"]),
        (payload, [name for name in payload if name != "Instructions.md"]),
        (payload, ["SQM/b.trx", "SQM/b.trx"]),
        ({name: data for name, data in payload.items() if name != "SQM/b.config"},
         ["Standard/a.trx", "SQM/b.trx"]),
        ({name: data for name, data in payload.items() if name != "Instructions.md"},
         ["Standard/a.trx", "SQM/b.trx"]),
    ):
        write_recipe(files, names)
        receipt_path.write_text(json.dumps(receipt | {"archive_sha256": digest(source.read_bytes())}),
                                encoding="utf-8")
        try:
            PACK(staging, staging / "rejected", selection, REVISION)
        except ValueError:
            assert not (staging / "rejected").exists()
        else:
            raise AssertionError("Accepted invalid recipe ZIP")


    # TP-Link v3 packaging keeps both the web-update image and the
    # stock-bootloader recovery image, with both hardware audits.
    c20_staging = staging / "archer"
    c20_staging.mkdir()
    c20_source = c20_staging / "archer.zip"
    c20_profiles = {}
    for profile in ("Standard", "Performance"):
        update = (profile + " TP-Link update").encode()
        recovery = (profile + " TP-Link recovery").encode()
        update_sha = digest(update)
        recovery_sha = digest(recovery)
        audit = {
            "model": "TL_C20-V4", "image_sha256": update_sha,
            "image_bytes": len(update), "recovery_sha256": recovery_sha,
            "uboot_header_crc_verified": True, "payload_crc_verified": True,
            "isolated_trx_contents_verified": True,
        }
        tplink_audit = {
            "board": "TL_C20-V4", "success": True, "image_sha256": update_sha,
            "recovery_sha256": recovery_sha, "hw_id": "0xc200004",
        }
        effective_config = b"CONFIG_PRODUCT=MT7628"
        requested_config = b"CONFIG_PRODUCT=MT7628\\n"
        requested_sha = digest(requested_config)
        config_validation = {
            "status": "validated", "source_sha": REVISION,
            "product": "TL_C20-V4", "profile": profile,
            "requested_config_sha256": requested_sha,
            "override_file": None, "overrides": [],
        }
        config_checks = {
            "product": "TL_C20-V4", "passed": True,
            "requested_config_sha256": requested_sha,
            "effective_config_sha256": digest(effective_config),
        }
        target_busybox_audit = {
            "success": True, "image_identity": {"model": "TL_C20-V4"},
            "checks": {"manual_config_propagation": True},
        }
        c20_profiles[profile] = {
            f"{profile}/TL_C20-V4-update.bin": update,
            f"{profile}/tp_recovery.bin": recovery,
            f"{profile}/image.json": json.dumps(audit).encode(),
            f"{profile}/tplink-image.json": json.dumps(tplink_audit).encode(),
            f"{profile}/firmware.effective.config": effective_config,
            f"{profile}/firmware-requested.config": requested_config,
            f"{profile}/firmware-config-validation.json": json.dumps(config_validation).encode(),
            f"{profile}/firmware-config-checks.json": json.dumps(config_checks).encode(),
            f"{profile}/target-busybox-audit.json": json.dumps(target_busybox_audit).encode(),
            f"{profile}/Інструкція.md": b"Install on stock TP-Link v4.",
        }
    c20_payload = {
        **c20_profiles["Standard"], **c20_profiles["Performance"],
        "Instructions.md": b"TP-Link Archer C20 v4 install guide",
        "Notices/example-LICENSE.txt": b"Notice",
    }

    def write_c20(files):
        with zipfile.ZipFile(c20_source, "w") as archive:
            for name, data in files.items():
                archive.writestr(name, data)
            archive.writestr("SHA256SUMS", "".join(
                f"{digest(files[name])}  {name}\n" for name in sorted(files)
            ))

    write_c20(c20_payload)
    c20_receipt = {
        "archive": c20_source.name, "archive_sha256": digest(c20_source.read_bytes()),
        "revision": REVISION, "build": "4", "tag": "archer-c20-v4-classic-build4",
        "toolchain_release": "fixture", "toolchain_archive_sha256": "b" * 64,
        "trx_sha256": {
            profile: digest(c20_payload[f"{profile}/TL_C20-V4-update.bin"])
            for profile in ("Standard", "Performance")
        },
    }
    (c20_staging / "release.json").write_text(json.dumps(c20_receipt), encoding="utf-8")
    c20_selection = {
        "profile": "All", "profiles": ["Standard", "Performance"],
        "product": "TL_C20-V4", "model": "TP-Link Archer C20 v4",
        "release_tag_prefix": "archer-c20-v4-classic-build",
        "image_format": "tplink-v3", "recovery": "tp_recovery.bin",
    }
    c20_output = c20_staging / "output"
    PACK(c20_staging, c20_output, c20_selection, REVISION)
    c20_zip = next(c20_output.glob("*.zip"))
    with zipfile.ZipFile(c20_zip) as archive:
        output = c20_output
        names = set(archive.namelist())
        manifest = json.loads((output / "verification/manifest.json").read_text())
        assert set(manifest["images"]) == {"Standard", "Performance"}
        for profile in ("Standard", "Performance"):
            image_record = manifest["images"][profile]
            assert image_record["format"] == "tplink-v3"
            assert image_record["recovery_path"] == f"{profile}/tp_recovery.bin"
            assert image_record["tplink_audit"] == f"{profile}/tplink-image.json"
            assert image_record["recovery_sha256"] == digest(c20_payload[f"{profile}/tp_recovery.bin"])
            assert f"{profile}/TL_C20-V4-update.bin" in names
            assert f"{profile}/tp_recovery.bin" in names
            assert f"{profile}/image.json" not in names
            assert f"{profile}/tplink-image.json" not in names
        for line in (output / "verification/SHA256SUMS").read_text().splitlines():
            checksum, name = line.split(None, 1)
            assert digest(archive.read(name)) == checksum

    missing_recovery = dict(c20_payload)
    missing_recovery.pop("Standard/tp_recovery.bin")
    write_c20(missing_recovery)
    c20_receipt["archive_sha256"] = digest(c20_source.read_bytes())
    (c20_staging / "release.json").write_text(json.dumps(c20_receipt), encoding="utf-8")
    try:
        PACK(c20_staging, c20_staging / "rejected", c20_selection, REVISION)
    except ValueError:
        assert not (c20_staging / "rejected").exists()
    else:
        raise AssertionError("Accepted TP-Link Builder package without tp_recovery.bin")

print("PASS: Builder TRX and TP-Link v3 profiles, update/recovery images, audits and checksums")
