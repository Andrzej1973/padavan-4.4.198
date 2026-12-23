#!/usr/bin/env python3
"""Verify Mi Mini release packaging requires the current SSP toolchain receipt."""
import hashlib
import importlib.util
from pathlib import Path
import tempfile

root = Path(__file__).resolve().parents[1]
path = root / "tools/package-mi-mini-release.py"
spec = importlib.util.spec_from_file_location("mi_mini_packager", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

with tempfile.TemporaryDirectory(prefix="mi-toolchain-gate-") as directory:
    root = Path(directory)
    trx = root / "image.trx"
    image = bytearray(64)
    image[36:44] = b"MI-MINI\0"
    trx.write_bytes(image)
    checksum = root / "image.sha"
    checksum.write_text(hashlib.sha256(image).hexdigest() + "  image.trx\n", encoding="ascii")
    config = root / "config"
    config.write_text("test\n", encoding="ascii")
    toolchain = root / "toolchain.sha"
    toolchain.write_text(module.TOOLCHAIN_SHA256 + "  " + module.TOOLCHAIN_ARCHIVE + "\n", encoding="ascii")
    package_dir = root / "release"
    module.package(trx, checksum, config, "100", "a" * 40, toolchain, package_dir)
    assert (package_dir / "release.json").is_file()
    bad = root / "old-toolchain.sha"
    bad.write_text("0" * 64 + "  " + module.TOOLCHAIN_ARCHIVE + "\n", encoding="ascii")
    try:
        module.package(trx, checksum, config, "101", "a" * 40, bad, root / "bad-release")
    except ValueError:
        pass
    else:
        raise AssertionError("Mi Mini release packager accepted an old toolchain receipt")

print("PASS Mi Mini release package requires the current SSP toolchain receipt")
