#!/usr/bin/env python3
"""Check that the bundle rejects invalid inner TRX checksums."""
import hashlib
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

print("PASS: bundle validates inner TRX checksum coverage, payload, configuration and installation instructions")
