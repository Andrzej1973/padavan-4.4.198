#!/usr/bin/env python3
"""Check TRX and TP-Link v3 image/recovery verification in the bundle."""
import hashlib
import json
from pathlib import Path
import runpy
import tempfile
import zipfile

assembler = runpy.run_path(str(Path(__file__).with_name("assemble-firmware-bundle.py")))
verify = assembler["verify_board_zip"]
name = "Standard/router.trx"
image = b"firmware"
digest = hashlib.sha256(image).hexdigest()

with tempfile.TemporaryDirectory() as work:
    for case, manifest, payload, valid in (
        ("valid", f"{digest}  {name}\n", image, True),
        ("recipient", f"{digest}  {name}\n", image, True),
        ("no-config", f"{digest}  {name}\n", image, False),
        ("no-guide", f"{digest}  {name}\n", image, False),
        ("modified", f"{digest}  {name}\n", b"changed", False),
        ("missing", "", image, False),
        ("duplicate", f"{digest}  {name}\n" * 2, image, False),
    ):
        path = Path(work) / f"{case}.zip"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr(name, payload)
            archive.writestr("SHA256SUMS", manifest)
            if case != "no-config":
                config = "Standard/router.config" if case == "valid" else "Standard/firmware.effective.config"
                archive.writestr(config, b"CONFIG_FIXTURE=y")
            if case != "no-guide":
                guide = "Standard/Інструкція.md" if case == "valid" else "Instructions.md"
                archive.writestr(guide, b"Installation guide")
        try:
            verify(path)
        except ValueError:
            if valid:
                raise
        else:
            assert valid, f"Accepted {case} archive"

receipt = {"revision": "a" * 40, "archive": "router.zip", "archive_sha256": digest}
verify_receipt = runpy.run_path(str(assembler["ENGINE"] / "assemble_bundle.py"))["verify_receipt"]
verify_receipt(receipt, "a" * 40, "router.zip", digest)
for field in receipt:
    try:
        verify_receipt({**receipt, field: "different"}, "a" * 40, "router.zip", digest)
    except ValueError:
        pass
    else:
        raise AssertionError(f"Accepted mismatched receipt field {field}")

package = Path(__file__).resolve().parents[1] / "package-rt-ac1200gu-three-images.py"
public_files = runpy.run_path(str(package))["public_profile_files"]
verified = {"router.trx": image, "firmware.effective.config": b"CONFIG_FIXTURE=y",
            "kernel.effective.config": b"CONFIG_KERNEL=y"}
for profile in ("Standard", "SQM", "IoT"):
    files = public_files(profile, verified)
    assert files[f"{profile}/router.trx"] == image
    assert files[f"{profile}/router.config"] == verified["firmware.effective.config"]
    assert files[f"{profile}/kernel.effective.config"] == verified["kernel.effective.config"]
    assert f"{profile}/firmware.effective.config" not in files
    guide = files[f"{profile}/Інструкція.md"].decode()
    assert "../Instructions.md" in guide
    assert ("RA2-UK.md" in guide and "RA2-EN.md" in guide) == (profile == "IoT")


def write_tplink_archive(path, missing_recovery=False, corrupt_audit=False):
    update = b"verified-tplink-update-image"
    recovery = b"verified-tplink-recovery-image"
    update_sha = hashlib.sha256(update).hexdigest()
    recovery_sha = hashlib.sha256(recovery).hexdigest()
    audit = {
        "model": "TL_C20-V4", "image_sha256": update_sha, "image_bytes": len(update),
        "recovery_sha256": recovery_sha, "uboot_header_crc_verified": True,
        "payload_crc_verified": True, "isolated_trx_contents_verified": True
    }
    tp_audit = {
        "board": "TL_C20-V4", "success": True, "image_sha256": update_sha,
        "recovery_sha256": recovery_sha, "hw_id": "0xc200004"
    }
    if corrupt_audit:
        audit["image_sha256"] = "0" * 64
    files = {
        "Standard/TL_C20-V4-update.bin": update,
        "Standard/tp_recovery.bin": recovery,
        "Standard/image.json": json.dumps(audit).encode(),
        "Standard/tplink-image.json": json.dumps(tp_audit).encode(),
        "Standard/firmware.effective.config": b"CONFIG_PRODUCT=MT7628",
        "Standard/Інструкція.md": b"Install the stock TP-Link v4 image.",
    }
    if missing_recovery:
        files.pop("Standard/tp_recovery.bin")
    checksums = "".join(
        f"{hashlib.sha256(data).hexdigest()}  {member}\n"
        for member, data in sorted(files.items())
    )
    with zipfile.ZipFile(path, "w") as archive:
        for member, data in files.items():
            archive.writestr(member, data)
        archive.writestr("SHA256SUMS", checksums)

with tempfile.TemporaryDirectory() as work:
    valid = Path(work) / "tplink-valid.zip"
    write_tplink_archive(valid)
    verify(valid)
    missing_recovery = Path(work) / "tplink-missing-recovery.zip"
    write_tplink_archive(missing_recovery, missing_recovery=True)
    try:
        verify(missing_recovery)
    except ValueError:
        pass
    else:
        raise AssertionError("Accepted TP-Link image without its recovery file")
    invalid_audit = Path(work) / "tplink-invalid-audit.zip"
    write_tplink_archive(invalid_audit, corrupt_audit=True)
    try:
        verify(invalid_audit)
    except ValueError:
        pass
    else:
        raise AssertionError("Accepted TP-Link image with a mismatched audit report")

print("PASS: bundle validates TRX and TP-Link v3 image/recovery checksum coverage, audits, configuration and instructions")
