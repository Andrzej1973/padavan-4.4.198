#!/usr/bin/env python3
"""Validate and publish every board release from one successful main bundle."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
TOOLCHAIN_RELEASE = "toolchain-source-ssp-v1"
TOOLCHAIN_SHA256 = "96aef96e44acadb0e84a11acdbd164f4a5b2f3803310a70431642d31f2850b1f"
HARDWARE_NOTICE = "NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE"


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def checksums(archive):
    members = archive.namelist()
    if len(members) != len(set(members)):
        raise ValueError("Release ZIP contains duplicate member names")
    if any(PurePosixPath(name).is_absolute() or ".." in PurePosixPath(name).parts for name in members):
        raise ValueError("Release ZIP contains an unsafe member path")
    if "SHA256SUMS" not in members:
        raise ValueError("Release ZIP has no root SHA256SUMS")
    declared = {}
    for line in archive.read("SHA256SUMS").decode("ascii").splitlines():
        match = re.fullmatch(r"([a-f0-9]{64})  (.+)", line)
        if not match or match.group(2) in declared:
            raise ValueError("Release ZIP has an invalid or duplicate checksum line")
        digest, name = match.groups()
        if name not in members or hashlib.sha256(archive.read(name)).hexdigest() != digest:
            raise ValueError(f"Release ZIP checksum mismatch: {name}")
        declared[name] = digest
    images = [name for name in members if name.lower().endswith(".trx")]
    if not images or any(name not in declared for name in images):
        raise ValueError("Every release ZIP must contain checksum-listed TRX images")


def checked_file(root, relative):
    if not isinstance(relative, str) or not relative or Path(relative).name != relative:
        raise ValueError("Release metadata archive name must be a basename")
    path = root / relative
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Release archive does not exist: {relative}")
    return path


def verify_bundle_checksums(bundle_dir, entries):
    expected = {}
    for board_id, entry in entries.items():
        records = entry.get("files")
        if not isinstance(records, list):
            raise ValueError(f"{board_id} has no file inventory in the bundle manifest")
        for record in records:
            if not isinstance(record, dict):
                raise ValueError(f"{board_id} has a malformed file inventory record")
            name, digest, size = record.get("name"), record.get("sha256"), record.get("bytes")
            member = PurePosixPath(name) if isinstance(name, str) else PurePosixPath(".")
            if (not isinstance(name, str) or member.is_absolute() or ".." in member.parts
                    or not member.parts or member.parts[0] != board_id):
                raise ValueError(f"{board_id} has an unsafe bundle file path")
            if not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
                raise ValueError(f"{board_id} has an invalid bundle file checksum")
            if type(size) is not int or size < 0 or name in expected:
                raise ValueError(f"{board_id} has an invalid or duplicate bundle file record")
            path = bundle_dir.joinpath(*member.parts)
            if path.is_symlink() or not path.is_file() or path.stat().st_size != size or sha256(path) != digest:
                raise ValueError(f"Bundle file does not match its manifest record: {name}")
            expected[name] = digest

    sums_path = bundle_dir / "SHA256SUMS"
    if not sums_path.is_file():
        raise ValueError("Bundle has no root SHA256SUMS")
    declared = {}
    for line in sums_path.read_text(encoding="ascii").splitlines():
        match = re.fullmatch(r"([a-f0-9]{64})  (.+)", line)
        if not match:
            raise ValueError("Bundle has an invalid SHA256SUMS line")
        digest, name = match.groups()
        if name in declared:
            raise ValueError(f"Bundle has duplicate checksum entry: {name}")
        declared[name] = digest
    if declared != expected:
        raise ValueError("Bundle SHA256SUMS does not exactly cover the manifest file inventory")


def validate_bundle(bundle_dir, boards, revision, run_id):
    bundle_dir = Path(bundle_dir).resolve()
    manifest_path = bundle_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict):
        raise ValueError("Bundle manifest must be a JSON object")
    if manifest.get("schema") != 1 or manifest.get("revision") != revision:
        raise ValueError("Bundle manifest revision does not match the main workflow SHA")
    if str(manifest.get("run_id")) != str(run_id):
        raise ValueError("Bundle manifest belongs to another workflow run")
    board_ids = {board["id"] for board in boards}
    entries = manifest.get("boards")
    if not isinstance(entries, dict) or set(entries) != board_ids:
        raise ValueError("Bundle must contain exactly every buildable board")
    if any(not isinstance(entry, dict) for entry in entries.values()):
        raise ValueError("Bundle manifest contains a malformed board entry")
    verify_bundle_checksums(bundle_dir, entries)

    releases = []
    tags = set()
    for board in boards:
        board_id = board["id"]
        entry = entries[board_id]
        if entry.get("revision") != revision:
            raise ValueError(f"{board_id} artifact was not built from this main SHA")
        build_run_id = str(entry.get("run_id", ""))
        if not re.fullmatch(r"[1-9][0-9]*", build_run_id):
            raise ValueError(f"{board_id} has an invalid source workflow run ID")
        if entry.get("artifact") != board["bundle"]["artifact"]:
            raise ValueError(f"{board_id} artifact name does not match boards.json")

        directory = bundle_dir / board_id
        metadata_path = directory / "release.json"
        notes_path = directory / "release-notes.md"
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        notes = notes_path.read_text(encoding="utf-8")
        if not isinstance(metadata, dict) or not isinstance(notes, str):
            raise ValueError(f"{board_id} release metadata or notes have the wrong format")
        if metadata.get("revision") != revision:
            raise ValueError(f"{board_id} release metadata has a different revision")
        if metadata.get("prerelease") is not True or metadata.get("hardware_tested") is not False:
            raise ValueError(f"{board_id} must be a prerelease marked not tested on hardware")
        if (metadata.get("toolchain_release") != TOOLCHAIN_RELEASE
                or metadata.get("toolchain_archive_sha256") != TOOLCHAIN_SHA256):
            raise ValueError(f"{board_id} does not use the pinned SSP toolchain")
        title = metadata.get("title")
        if not isinstance(title, str) or HARDWARE_NOTICE not in notes or HARDWARE_NOTICE not in title:
            raise ValueError(f"{board_id} release is missing the exact hardware status label")
        if "/compare/" not in notes:
            raise ValueError(f"{board_id} release notes do not link to the previous board build")

        tag = metadata.get("tag", "")
        prefix = board["bundle"].get("release_tag_prefix")
        if (not isinstance(prefix, str) or not isinstance(tag, str)
                or not re.fullmatch(re.escape(prefix) + r"[1-9][0-9]*", tag)):
            raise ValueError(f"{board_id} release tag does not match boards.json")
        if tag in tags:
            raise ValueError(f"Duplicate release tag: {tag}")
        tags.add(tag)
        if not title.strip():
            raise ValueError(f"{board_id} has no release title")
        if not isinstance(metadata.get("archive_sha256"), str) or not re.fullmatch(
                r"[a-f0-9]{64}", metadata["archive_sha256"]):
            raise ValueError(f"{board_id} has an invalid outer ZIP checksum")

        archive_path = checked_file(directory, metadata.get("archive"))
        archive_hash = sha256(archive_path)
        if archive_hash != metadata["archive_sha256"]:
            raise ValueError(f"{board_id} outer ZIP checksum does not match release.json")
        with zipfile.ZipFile(archive_path) as archive:
            if archive.testzip() is not None:
                raise ValueError(f"{board_id} release ZIP failed its CRC check")
            checksums(archive)

        build = str(metadata.get("build", ""))
        if not re.fullmatch(r"[1-9][0-9]{0,5}", build) or str(entry.get("build")) != build:
            raise ValueError(f"{board_id} build number does not match the bundle manifest")
        files = {item.get("name"): item for item in entry.get("files", []) if isinstance(item, dict)}
        for name, path in ((f"{board_id}/release.json", metadata_path),
                           (f"{board_id}/release-notes.md", notes_path),
                           (f"{board_id}/{archive_path.name}", archive_path)):
            record = files.get(name)
            if record is None or record.get("sha256") != sha256(path) or record.get("bytes") != path.stat().st_size:
                raise ValueError(f"{board_id} bundle manifest does not verify {name}")
        releases.append({"board": board_id, "tag": tag, "title": title,
                         "archive": archive_path, "notes": notes, "build_run_id": build_run_id})

    return releases


def require_missing(repo, resource):
    result = subprocess.run(["gh", "api", f"repos/{repo}/{resource}"],
                            capture_output=True, text=True)
    if result.returncode == 0:
        raise ValueError(f"GitHub resource already exists: {resource}")
    if "HTTP 404" not in result.stderr:
        raise RuntimeError(f"Cannot verify GitHub resource {resource}: {result.stderr.strip()}")


def publish(releases, repo, revision, run_id):
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        raise ValueError("Expected repository in OWNER/NAME form")
    for release in releases:
        require_missing(repo, f"releases/tags/{release['tag']}")
        require_missing(repo, f"git/ref/tags/{release['tag']}")

    run_url = f"https://github.com/{repo}/actions/runs/{run_id}"
    with tempfile.TemporaryDirectory(prefix="padavan-release-notes-") as temporary:
        for release in releases:
            notes_path = Path(temporary) / f"{release['board']}.md"
            build_url = f"https://github.com/{repo}/actions/runs/{release['build_run_id']}"
            notes_path.write_text(
                release["notes"].rstrip()
                + f"\n\nPackage built in workflow run [{release['build_run_id']}]({build_url}) "
                + f"and published by router-firmware-bundle run [{run_id}]({run_url}).\n",
                encoding="utf-8",
            )
            subprocess.run([
                "gh", "release", "create", release["tag"], str(release["archive"]),
                "--repo", repo, "--target", revision, "--prerelease", "--latest=false",
                "--title", release["title"], "--notes-file", str(notes_path),
            ], check=True)
            print(f"Published {release['board']}: {release['tag']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY"))
    parser.add_argument("--validate-only", action="store_true", help="validate packages without GitHub writes")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-f0-9]{40}", args.revision):
        raise SystemExit("Expected a complete main commit SHA")
    if not re.fullmatch(r"[1-9][0-9]*", str(args.run_id)):
        raise SystemExit("Expected a numeric GitHub Actions run ID")
    sys.path.insert(0, str(ROOT / "tools/repository"))
    from board_catalog import load
    boards = [board for board in load(ROOT) if board["build_enabled"] and "bundle" in board]
    try:
        releases = validate_bundle(args.bundle, boards, args.revision, args.run_id)
        print(f"Validated {len(releases)} board release packages from main revision {args.revision}")
        if args.validate_only:
            return
        if not args.repo:
            raise ValueError("Repository is required for publication")
        publish(releases, args.repo, args.revision, args.run_id)
    except (OSError, ValueError, json.JSONDecodeError, zipfile.BadZipFile, RuntimeError) as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    main()
