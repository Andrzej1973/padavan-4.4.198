#!/usr/bin/env python3
"""Check that the bundle rejects invalid inner TRX checksums."""
import hashlib
from pathlib import Path
import runpy
import tempfile
import zipfile

verify = runpy.run_path(str(Path(__file__).with_name("assemble-firmware-bundle.py")))["verify_board_zip"]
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

print("PASS: bundle validates inner TRX checksum coverage, payload, configuration and installation instructions")
