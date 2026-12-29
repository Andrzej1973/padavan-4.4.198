#!/usr/bin/env python3
"""Test the pinned Inadyn upgrade against a disposable Padavan package tree."""
import hashlib
import importlib.util
import json
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("prepare_inadyn", ROOT / "tools/prepare-inadyn.py")
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


with tempfile.TemporaryDirectory(prefix="inadyn-prep-check-") as temporary:
    root = Path(temporary)
    source_dir = root / "source/inadyn-2.13.0"
    source_dir.mkdir(parents=True)
    (source_dir / "configure.ac").write_text("AC_INIT([inadyn],[2.13.0])\n")
    archive = root / "source/inadyn-2.13.0.tar.xz"
    with tarfile.open(archive, "w:xz") as package:
        package.add(source_dir, arcname="inadyn-2.13.0")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    lock = root / ".internal/firmware/dependencies/sources.lock.json"
    lock.parent.mkdir(parents=True)
    lock.write_text(json.dumps({"sources": [{
        "id": "inadyn-wr1200js-candidate", "revision": "2.13.0",
        "repository_archive": "source/inadyn-2.13.0.tar.xz", "sha256": digest,
    }]}))
    sdk = root / "sdk"
    package_dir = sdk / "trunk/user/inadyn"
    package_dir.mkdir(parents=True)
    makefile = package_dir / "Makefile"
    makefile.write_text(
        "SRC_NAME = inadyn-2.12.0\n"
        "SRC_URL = https://example.invalid/v2.12.0/$(SRC_NAME).tar.xz\n"
    )

    assert module.prepare(sdk, lock, repository_root=root) == digest
    prepared = makefile.read_text()
    assert "inadyn-2.13.0" in prepared and "/v2.13.0/" in prepared
    assert hashlib.sha256((package_dir / "inadyn-2.13.0.tar.xz").read_bytes()).hexdigest() == digest
    # The SDK build never runs extract_test, so preparation must unpack the source.
    assert (package_dir / "inadyn-2.13.0/configure.ac").read_text().startswith("AC_INIT([inadyn],[2.13.0])")
    assert module.prepare(sdk, lock, repository_root=root) == digest

    makefile.write_text("SRC_NAME = inadyn-2.11.0\nSRC_URL = unsupported\n")
    try:
        module.prepare(sdk, lock, repository_root=root)
    except ValueError:
        pass
    else:
        raise AssertionError("Unexpected Inadyn base recipe was accepted")

print("PASS Inadyn 2.13.0 preparation, extraction, hash pin, idempotency and unexpected-base rejection")
