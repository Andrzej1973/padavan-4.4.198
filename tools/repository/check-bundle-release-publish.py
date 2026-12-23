#!/usr/bin/env python3
"""Check that aggregate releases require one fully verified main bundle."""
import hashlib
import json
import runpy
import tempfile
import zipfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
publisher = runpy.run_path(str(ROOT / "tools/repository/publish-bundle-releases.py"))
validate_bundle = publisher["validate_bundle"]
notice = publisher["HARDWARE_NOTICE"]
# This regression runs inside every WR1200JS profile build after the workflow
# selects SQM by editing configs.build/wr1200js.config in the job checkout.
# Read board metadata directly so the test does not treat the temporary SQM
# selection as a broken Standard catalogue profile.
catalog = json.loads((ROOT / "boards.json").read_text(encoding="utf-8"))
boards = [b for b in catalog["boards"] if b["build_enabled"] and "bundle" in b]
revision = "1" * 40
run_id = 123456789


def put_bundle(root):
    manifest = {"schema": 1, "revision": revision, "run_id": run_id, "boards": {}}
    bundle_sums = []
    for index, board in enumerate(boards, 1):
        board_id = board["id"]
        directory = root / board_id
        directory.mkdir(exist_ok=True)
        archive_name = f"{board_id}-build{index}.zip"
        image_name = "profile/firmware.trx"
        image = b"fixture trx " + board_id.encode()
        checksum = hashlib.sha256(image).hexdigest()
        zip_path = directory / archive_name
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(image_name, image)
            archive.writestr("SHA256SUMS", f"{checksum}  {image_name}\n")
        digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
        prefix = board["bundle"]["release_tag_prefix"]
        tag = prefix + str(index + 100)
        metadata = {
            "build": str(index + 100), "revision": revision, "archive": archive_name,
            "archive_sha256": digest, "tag": tag, "title": f"{board_id} ({notice})",
            "toolchain_release": "toolchain-source-ssp-v1",
            "toolchain_archive_sha256": publisher["TOOLCHAIN_SHA256"],
            "prerelease": True, "hardware_tested": False,
        }
        (directory / "release.json").write_text(json.dumps(metadata) + "\n", encoding="utf-8")
        (directory / "release-notes.md").write_text(
            f"{notice}\nCompare source history with /compare/previous-tag...{revision}.\n", encoding="utf-8"
        )
        files = []
        for path in (directory / archive_name, directory / "release.json", directory / "release-notes.md"):
            name = f"{board_id}/{path.name}"
            file_sha = hashlib.sha256(path.read_bytes()).hexdigest()
            files.append({"name": name, "bytes": path.stat().st_size, "sha256": file_sha})
            bundle_sums.append(f"{file_sha}  {name}")
        manifest["boards"][board_id] = {
            "revision": revision, "run_id": run_id, "artifact": board["bundle"]["artifact"],
            "rebuilt": True, "build": str(index + 100), "files": files,
        }
    (root / "manifest.json").write_text(json.dumps(manifest) + "\n", encoding="utf-8")
    (root / "SHA256SUMS").write_text("\n".join(sorted(bundle_sums)) + "\n", encoding="ascii")


def refresh_bundle_index(root):
    manifest_path = root / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    sums = []
    for entry in manifest["boards"].values():
        for record in entry["files"]:
            path = root / record["name"]
            data = path.read_bytes()
            record["bytes"] = len(data)
            record["sha256"] = hashlib.sha256(data).hexdigest()
            sums.append(f"{record['sha256']}  {record['name']}")
    manifest_path.write_text(json.dumps(manifest) + "\n", encoding="utf-8")
    (root / "SHA256SUMS").write_text("\n".join(sorted(sums)) + "\n", encoding="ascii")


def rejected(root, boards_arg=boards):
    try:
        validate_bundle(root, boards_arg, revision, run_id)
    except (OSError, ValueError, json.JSONDecodeError, zipfile.BadZipFile):
        return
    raise AssertionError("Invalid release bundle was accepted")


with tempfile.TemporaryDirectory(prefix="bundle-release-check-") as temporary:
    root = Path(temporary) / "bundle"
    root.mkdir()
    put_bundle(root)
    result = validate_bundle(root, boards, revision, run_id)
    assert len(result) == len(boards)
    assert {item["board"] for item in result} == {board["id"] for board in boards}

    manifest_path = root / "manifest.json"
    reused = json.loads(manifest_path.read_text())
    for entry in reused["boards"].values():
        entry["rebuilt"] = False
        entry["run_id"] = run_id - 1
    manifest_path.write_text(json.dumps(reused) + "\n")
    assert len(validate_bundle(root, boards, revision, run_id)) == len(boards)

    original = manifest_path.read_text()
    manifest = json.loads(original)
    manifest["revision"] = "2" * 40
    manifest_path.write_text(json.dumps(manifest))
    rejected(root)
    manifest = json.loads(original)
    manifest["boards"][boards[0]["id"]]["revision"] = "2" * 40
    manifest_path.write_text(json.dumps(manifest))
    rejected(root)
    manifest = json.loads(original)
    manifest["boards"].pop(boards[0]["id"])
    manifest_path.write_text(json.dumps(manifest))
    rejected(root)
    manifest_path.write_text(original)

    first = root / boards[0]["id"]
    metadata_path = first / "release.json"
    original_metadata = metadata_path.read_text()
    metadata = json.loads(original_metadata)
    metadata["toolchain_archive_sha256"] = "0" * 64
    metadata_path.write_text(json.dumps(metadata))
    refresh_bundle_index(root)
    rejected(root)
    metadata = json.loads(original_metadata)
    metadata["toolchain_archive_sha256"] = publisher["TOOLCHAIN_SHA256"]
    metadata_path.write_text(json.dumps(metadata))
    notes_path = first / "release-notes.md"
    notes_path.write_text("Missing hardware label\n")
    refresh_bundle_index(root)
    rejected(root)
    put_bundle(root)
    archive_path = root / boards[0]["id"] / json.loads((root / boards[0]["id"] / "release.json").read_text())["archive"]
    archive_path.write_bytes(archive_path.read_bytes() + b"corrupt")
    refresh_bundle_index(root)
    rejected(root)

with tempfile.TemporaryDirectory(prefix="bundle-release-preflight-") as temporary:
    root = Path(temporary) / "bundle"
    root.mkdir()
    put_bundle(root)
    releases = validate_bundle(root, boards, revision, run_id)
    calls = []

    def missing_gh_resource(command, **kwargs):
        calls.append(command)
        if command[:2] == ["gh", "api"]:
            return SimpleNamespace(returncode=1, stderr="gh: Not Found (HTTP 404)")
        return SimpleNamespace(returncode=0, stderr="")

    with patch("subprocess.run", side_effect=missing_gh_resource):
        publisher["publish"](releases, "Andrzej1973/padavan-4.4.198", revision, run_id)
    create_positions = [index for index, command in enumerate(calls) if command[:3] == ["gh", "release", "create"]]
    api_positions = [index for index, command in enumerate(calls) if command[:2] == ["gh", "api"]]
    assert len(api_positions) == 2 * len(boards) and len(create_positions) == len(boards)
    assert max(api_positions) < min(create_positions), "All tags must be preflighted before any release is created"

    calls.clear()

    def existing_gh_resource(command, **kwargs):
        calls.append(command)
        if command[:2] == ["gh", "api"]:
            if "/releases/tags/" in command[2]:
                return SimpleNamespace(returncode=0, stderr="")
            return SimpleNamespace(returncode=1, stderr="gh: Not Found (HTTP 404)")
        return SimpleNamespace(returncode=0, stderr="")

    try:
        with patch("subprocess.run", side_effect=existing_gh_resource):
            publisher["publish"](releases, "Andrzej1973/padavan-4.4.198", revision, run_id)
    except ValueError:
        pass
    else:
        raise AssertionError("Existing release tag was accepted")
    assert not any(command[:3] == ["gh", "release", "create"] for command in calls)

print("PASS aggregate release requires all boards rebuilt from one main SHA, exact SSP receipts, hardware labels, checksums, intact ZIPs and complete tag preflight")
