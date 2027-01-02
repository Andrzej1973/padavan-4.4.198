#!/usr/bin/env python3
"""Exercise the shared firmware ZIP writer against invalid notice payloads."""
from pathlib import Path
import runpy
import tempfile
import warnings
import zipfile

ROOT = Path(__file__).resolve().parents[1]
tools = runpy.run_path(str(ROOT / "tools/package-wr1200js-release.py"))
expected = {"Notices/component-LICENSE": b"Exact license bytes\n"}
name, data = next(iter(expected.items()))

payload = {**expected, "Standard/router.trx": b"firmware",
           "Standard/router.config": b"config", "Standard/Instructions.md": b"guide"}
manifest = tools["checksum_manifest"](payload).decode().splitlines()
assert {path: digest for digest, path in (line.split("  ", 1) for line in manifest)} == {
    path: tools["sha256"](data) for path, data in payload.items()
}

with tempfile.TemporaryDirectory() as work:
    directory = Path(work)
    tools["write_release_zip"](directory / "valid.zip", expected, [name], (2026, 1, 1, 0, 0, 0))

    incomplete = directory / "incomplete.zip"
    try:
        tools["write_release_zip"](incomplete, expected, [], (2026, 1, 1, 0, 0, 0))
    except ValueError:
        assert not incomplete.exists()
    else:
        raise AssertionError("Published a ZIP without its expected notice")

    for case, entries in {
        "missing": [],
        "extra": [(name, data), ("Notices/unexpected-LICENSE", data)],
        "duplicate": [(name, data), (name, data)],
        "altered": [(name, b"wrong bytes")],
    }.items():
        package = directory / f"{case}.zip"
        with warnings.catch_warnings(), zipfile.ZipFile(package, "w") as archive:
            warnings.filterwarnings("ignore", message="Duplicate name:", category=UserWarning)
            for entry, payload in entries:
                archive.writestr(entry, payload)
        try:
            tools["verify_zip_notices"](package, expected)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Accepted {case} ZIP notice")

print("PASS: missing, extra, duplicate and altered ZIP notices rejected")

versions = {
    "curl": "8.24.0", "dropbear": "2026.95", "inadyn": "2.13.0",
    "c-ares": "1.34.9", "ntfs-3g": "2026.12.17", "tcpdump": "4.99.7",
    "miniupnpd": "2.3.14", "pcre2": "10.50", "openssl": "3.5.10",
}
services = {name: {"enabled": True, "expected_version": version}
            for name, version in versions.items()}
report = {"services": services, "features": {"dnsmasq_regex": True}}
notices = tools["dependency_notices"](ROOT, [report])
for label in ("inadyn-2.13.0-COPYING", "c-ares-1.34.9-LICENSE.md",
              "ntfs-3g-2026.12.17-COPYING", "ntfs-3g-2026.12.17-COPYING.LIB",
              "tcpdump-4.99.7-LICENSE", "pcre2-10.50-LICENCE.md"):
    assert notices[label].strip(), label

del services["pcre2"]
try:
    tools["dependency_notices"](ROOT, [report])
except ValueError as error:
    assert "pcre2" in str(error)
else:
    raise AssertionError("Accepted DNSMasq regex without PCRE2 version evidence")
report["features"]["pcre2"] = False
assert "pcre2-10.50-LICENCE.md" not in tools["dependency_notices"](ROOT, [report])
del report["features"]["pcre2"]
report["features"]["dnsmasq_regex"] = False
assert "pcre2-10.50-LICENCE.md" not in tools["dependency_notices"](ROOT, [report])
print("PASS: package selected pinned runtime notices and required PCRE2 evidence for regex")
