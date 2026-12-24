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
    options = ["LPRD", "USBIP", "WIREGUARD", "AMNEZIAWG", "WR_BAND_STEERING", "IPSET"]
    config.write_text("".join(f"CONFIG_FIRMWARE_INCLUDE_{name}=y\n" for name in options), encoding="ascii")
    text = module.features(config.read_text(encoding="ascii"))
    assert "IPSet" in text and "Zapret2" not in text and "exFAT" not in text
    try:
        module.features("CONFIG_FIRMWARE_INCLUDE_LPRD=y\n")
    except ValueError:
        pass
    else:
        raise AssertionError("The packager accepted notes for features that the build does not have")
    toolchain = root / "toolchain.sha"
    toolchain.write_text(module.TOOLCHAIN_SHA256 + "  " + module.TOOLCHAIN_ARCHIVE + "\n", encoding="ascii")
    service_versions = root / "service-versions.json"
    service_versions.write_text(module.json.dumps({
        "board": "MI-MINI", "success": True, "services": {
            "inadyn": {"enabled": True, "expected_version": "2.13.0"},
            "curl": {"enabled": True, "expected_version": "8.24.0"},
            "dropbear": {"enabled": True, "expected_version": "2026.95"},
            "openssl": {"enabled": True, "expected_version": "3.5.10"},
            "tcpdump": {"enabled": False, "expected_version": "4.99.7"},
        },
    }))
    wnm_report = root / "wnm-image.json"
    wnm_report.write_text(module.json.dumps({"model": "MI-MINI", "success": True}))
    package_dir = root / "release"
    module.package(trx, checksum, config, "100", "a" * 40, toolchain,
                   service_versions, wnm_report, package_dir)
    assert (package_dir / "release.json").is_file()
    with module.zipfile.ZipFile(next(package_dir.glob("*.zip"))) as archive:
        assert "MiMini/shared-service-versions.json" in archive.namelist()
        assert "MiMini/wifi-5g-wnm-image.json" in archive.namelist()
    bad = root / "old-toolchain.sha"
    bad.write_text("0" * 64 + "  " + module.TOOLCHAIN_ARCHIVE + "\n", encoding="ascii")
    try:
        module.package(trx, checksum, config, "101", "a" * 40, bad,
                       service_versions, wnm_report, root / "bad-release")
    except ValueError:
        pass
    else:
        raise AssertionError("Mi Mini release packager accepted an old toolchain receipt")

print("PASS Mi Mini release package requires the current SSP toolchain receipt")
