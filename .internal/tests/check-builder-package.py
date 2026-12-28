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
    payload = {"Standard/a.trx": b"standard", "SQM/b.trx": b"sqm"}
    with zipfile.ZipFile(source, "w") as archive:
        for name, data in payload.items():
            archive.writestr(name, data)
        archive.writestr("SHA256SUMS", "".join(
            f"{digest(data)}  {name}\n" for name, data in payload.items()
        ))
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
        assert set(json.loads(archive.read("manifest.json"))["images"]) == {"SQM"}
        assert "Standard/a.trx" not in archive.namelist()
        for line in archive.read("SHA256SUMS").decode().splitlines():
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

print("PASS: Builder profile selection, manifest, checksums and invalid receipts")
