#!/usr/bin/env python3
"""Verify the recipe ZIP and package the profiles selected in Builder."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile

BUILDER_VERSION = "0.1.0"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def package(staging, output, selection, revision):
    receipt = json.loads((staging / "release.json").read_text(encoding="utf-8"))
    build = str(receipt["build"])
    if not build.isascii() or not build.isdecimal():
        raise ValueError("Invalid build number in the build receipt")
    if receipt.get("tag") != selection["release_tag_prefix"] + build:
        raise ValueError("Recipe receipt belongs to a different board or build")
    archive_name = receipt["archive"]
    if Path(archive_name).name != archive_name or not archive_name.endswith(".zip"):
        raise ValueError("Invalid archive name in the build receipt")
    source = staging / archive_name
    if receipt["revision"] != revision or sha256(source.read_bytes()) != receipt["archive_sha256"]:
        raise ValueError("Recipe archive differs from the build receipt or source revision")

    profile = selection["profile"]
    profiles = selection["profiles"] if profile == "All" else [profile]
    with zipfile.ZipFile(source) as archive:
        files = {}
        for entry in archive.infolist():
            if entry.is_dir():
                continue
            name = entry.filename
            path = PurePosixPath(name)
            if path.is_absolute() or ".." in path.parts or path.as_posix() != name or "\\" in name:
                raise ValueError(f"Unsafe archive entry {name}")
            if name in files:
                raise ValueError(f"Duplicate archive entry {name}")
            files[name] = archive.read(entry)
    checked = set()
    for line in files.pop("SHA256SUMS").decode("utf-8").splitlines():
        digest, name = line.split(None, 1)
        if name in checked or name not in files or sha256(files[name]) != digest:
            raise ValueError(f"Recipe checksum failed for {name}")
        checked.add(name)

    images = {}
    verification = set()
    delivery = {name for name in files if name == "Instructions.md" or name.startswith("Notices/")}
    image_format = selection.get("image_format", "trx")
    if image_format not in ("trx", "tplink-v3"):
        raise ValueError(f"Unsupported Builder image format: {image_format}")
    image_suffix = ".bin" if image_format == "tplink-v3" else ".trx"
    recovery_name = selection.get("recovery", "tp_recovery.bin") if image_format == "tplink-v3" else None
    for selected in profiles:
        matches = [name for name in files
                   if name.startswith(selected + "/") and name.endswith(image_suffix)
                   and name.rsplit("/", 1)[-1] != "tp_recovery.bin"]
        image, = matches
        digest = sha256(files[image])
        # The existing recipe receipt keeps the trx_sha256 field name for both
        # raw TRX recipients and TP-Link-wrapped update images.
        if image not in checked or receipt["trx_sha256"][selected] != digest:
            raise ValueError(f"Firmware image checksum failed for {selected}")
        config = next((name for name in (
            str(PurePosixPath(image).with_suffix(".config")),
            f"{selected}/firmware.effective.config",
            f"{selected}/firmware.config",
        ) if files.get(name, b"").strip()), None)
        if config is None or config not in checked:
            raise ValueError(f"Recipe build configuration is missing or unchecked for {selected}")
        guide = next((name for name in (f"{selected}/Інструкція.md", "Instructions.md")
                      if files.get(name, b"").strip()), None)
        if guide is None or guide not in checked:
            raise ValueError(f"Recipe installation guide is missing or unchecked for {selected}")
        image_record = {"path": image, "sha256": digest, "config": config,
                        "config_sha256": sha256(files[config]), "instructions": guide,
                        "verification": "passed in recipe", "format": image_format}
        delivery.update((image, config, guide))
        config_evidence_names = {
            "firmware-requested.config",
            "firmware-config-validation.json",
            "firmware-config-checks.json",
            "target-busybox-audit.json",
        }
        config_evidence = {
            name for name in files
            if name.startswith(selected + "/") and PurePosixPath(name).name in config_evidence_names
        }
        if {PurePosixPath(name).name for name in config_evidence} != config_evidence_names:
            raise ValueError(f"Missing manual-config evidence in {selected} profile ZIP")
        if not config_evidence <= checked:
            raise ValueError(f"Manual-config evidence lacks checksums for {selected}")
        validation_name = f"{selected}/firmware-config-validation.json"
        checks_name = f"{selected}/firmware-config-checks.json"
        audit_name = f"{selected}/target-busybox-audit.json"
        validation = json.loads(files[validation_name])
        config_check = json.loads(files[checks_name])
        target_audit = json.loads(files[audit_name])
        if (validation.get("status"), validation.get("source_sha"), validation.get("product"),
                validation.get("profile")) != ("validated", revision, selection["product"], selected):
            raise ValueError(f"Manual-config validation does not match {selected} profile provenance")
        if (config_check.get("product"), config_check.get("passed"),
                config_check.get("effective_config_sha256")) != (
                selection["product"], True, sha256(files[config])):
            raise ValueError(f"Effective config differs from the Kconfig validation report for {selected}")
        if (target_audit.get("image_identity", {}).get("model"), target_audit.get("success"),
                target_audit.get("checks", {}).get("manual_config_propagation")) != (
                selection["product"], True, True):
            raise ValueError(f"Exact-image config audit failed for {selected}")
        image_record["configuration"] = {
            "requested_config": f"{selected}/firmware-requested.config",
            "validation_report": validation_name,
            "validation_report_sha256": sha256(files[validation_name]),
            "requested_config_sha256": validation.get("requested_config_sha256"),
            "override_file": validation.get("override_file"),
            "overrides": validation.get("overrides", []),
            "effective_config_sha256": config_check.get("effective_config_sha256"),
            "target_busybox_audit": audit_name,
            "target_busybox_audit_sha256": sha256(files[audit_name]),
        }
        verification.update(config_evidence)
        delivery.update(f"{selected}/{name}" for name in (
            "RA2-UK.md", "RA2-EN.md",
            "WR1200JS-RA2-USER-GUIDE-UK.md", "WR1200JS-RA2-USER-GUIDE-EN.md",
        ) if f"{selected}/{name}" in files)
        if image_format == "tplink-v3":
            recovery = f"{selected}/{recovery_name}"
            image_audit = f"{selected}/image.json"
            tplink_audit = f"{selected}/tplink-image.json"
            required = (recovery, image_audit, tplink_audit)
            if any(name not in files or name not in checked for name in required):
                raise ValueError(f"TP-Link update, recovery or audit file is missing/unchecked for {selected}")
            recovery_digest = sha256(files[recovery])
            audit = json.loads(files[image_audit].decode("utf-8"))
            tplink = json.loads(files[tplink_audit].decode("utf-8"))
            if (audit.get("model"), audit.get("image_sha256"), audit.get("image_bytes"),
                    audit.get("recovery_sha256")) != (
                    selection["product"], digest, len(files[image]), recovery_digest):
                raise ValueError(f"TP-Link image audit does not match update/recovery files for {selected}")
            if not all(audit.get(key) is True for key in (
                    "uboot_header_crc_verified", "payload_crc_verified", "isolated_trx_contents_verified")):
                raise ValueError(f"TP-Link update header/payload checks did not pass for {selected}")
            if (tplink.get("board"), tplink.get("success"), tplink.get("image_sha256"),
                    tplink.get("recovery_sha256"), tplink.get("hw_id")) != (
                    selection["product"], True, digest, recovery_digest, "0xc200004"):
                raise ValueError(f"TP-Link v3 header audit does not match selected board for {selected}")
            image_record.update({"recovery_path": recovery, "recovery_sha256": recovery_digest,
                                 "image_audit": image_audit, "tplink_audit": tplink_audit})
            delivery.add(recovery)
            verification.update((image_audit, tplink_audit))
        images[selected] = image_record
    unchecked = delivery - checked
    if unchecked:
        raise ValueError(f"Recipe lacks checksums for delivered files: {', '.join(sorted(unchecked))}")
    payload = {name: files[name] for name in delivery}
    manifest = {
        "builder": "Padavan Classic Builder", "builder_version": BUILDER_VERSION,
        "firmware_revision": revision, "build": receipt["build"],
        "model": selection["model"], "product": selection["product"],
        "toolchain": receipt["toolchain_release"],
        "toolchain_sha256": receipt["toolchain_archive_sha256"], "images": images,
    }
    output.mkdir(parents=True, exist_ok=True)
    target = output / f"{selection['product']}-Classic-{profile}-build{receipt['build']}.zip"
    with zipfile.ZipFile(target, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(payload.items()):
            entry = zipfile.ZipInfo(name)
            archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)
    archive_sha = sha256(target.read_bytes())
    manifest.update({"archive": target.name, "archive_sha256": archive_sha})
    evidence = output / "verification"
    evidence.mkdir()
    for name in sorted(verification):
        report = evidence / name
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_bytes(files[name])
    (evidence / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (evidence / "SHA256SUMS").write_text(
        "".join(f"{sha256(data)}  {name}\n" for name, data in sorted(payload.items())),
        encoding="utf-8",
    )
    print(f"{target.name}: {archive_sha}")
