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
        ("modified", f"{digest}  {name}\n", b"changed", False),
        ("missing", "", image, False),
        ("duplicate", f"{digest}  {name}\n" * 2, image, False),
    ):
        path = Path(work) / f"{case}.zip"
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr(name, payload)
            archive.writestr("SHA256SUMS", manifest)
        try:
            verify(path)
        except ValueError:
            if valid:
                raise
        else:
            assert valid, f"Accepted {case} archive"

print("PASS: bundle validates inner TRX checksum coverage and payload")
