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
    payload = {
        "Standard/a.trx": b"standard", "SQM/b.trx": b"sqm",
        "SQM/b.config": b"CONFIG_FIRMWARE_INCLUDE_SQM=y",
        "SQM/kernel.effective.config": b"CONFIG_NET=y",
        "SQM/image.json": b"{}",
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
        assert set(json.loads(archive.read("manifest.json"))["images"]) == {"SQM"}
        assert "Standard/a.trx" not in archive.namelist()
        assert archive.read("SQM/b.config") == payload["SQM/b.config"]
        assert archive.read("Notices/example-LICENSE.txt")
        assert "SQM/kernel.effective.config" not in archive.namelist()
        assert "SQM/image.json" not in archive.namelist()
        selected = json.loads(archive.read("manifest.json"))["images"]["SQM"]
        assert selected["config"] == "SQM/b.config"
        assert selected["config_sha256"] == digest(payload["SQM/b.config"])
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

print("PASS: Builder profile selection, manifest, checksums and invalid receipts")
