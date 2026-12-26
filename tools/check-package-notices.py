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
