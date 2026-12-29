#!/usr/bin/env python3
"""Stage the repository-pinned Inadyn 2.13.0 source in an assembled Padavan SDK."""
import argparse
import hashlib
import json
import tarfile
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
SOURCE_ID = "inadyn-wr1200js-candidate"
BASE_VERSION = "2.12.0"
PINNED_VERSION = "2.13.0"


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def prepare(sdk, source_lock, repository_root=ROOT):
    sdk = Path(sdk).resolve()
    source_lock = Path(source_lock).resolve()
    records = {record.get("id"): record for record in json.loads(source_lock.read_text(encoding="utf-8"))["sources"]}
    record = records.get(SOURCE_ID)
    if not record or record.get("revision") != PINNED_VERSION:
        raise ValueError("Pinned Inadyn 2.13.0 source record is missing")
    archive = repository_root / record["repository_archive"]
    if not archive.is_file() or sha256(archive) != record["sha256"]:
        raise ValueError("Pinned Inadyn 2.13.0 source archive is missing or has the wrong SHA-256")
    with tarfile.open(archive, "r:xz") as package:
        if not any(member.name == f"inadyn-{PINNED_VERSION}/configure.ac" for member in package.getmembers()):
            raise ValueError("Inadyn archive does not contain the pinned 2.13.0 source")

    directory = sdk / "trunk/user/inadyn"
    makefile = directory / "Makefile"
    text = makefile.read_text(encoding="utf-8")
    old_name = f"SRC_NAME = inadyn-{BASE_VERSION}"
    new_name = f"SRC_NAME = inadyn-{PINNED_VERSION}"
    old_url = f"/v{BASE_VERSION}/$(SRC_NAME).tar.xz"
    new_url = f"/v{PINNED_VERSION}/$(SRC_NAME).tar.xz"
    if old_name in text:
        if text.count(old_name) != 1 or text.count(old_url) != 1:
            raise ValueError("Unexpected Inadyn 2.12.0 package recipe")
        updated = text.replace(old_name, new_name, 1).replace(old_url, new_url, 1)
        temporary = makefile.with_suffix(".Makefile.tmp")
        temporary.write_text(updated, encoding="utf-8")
        temporary.replace(makefile)
    elif text.count(new_name) != 1 or text.count(new_url) != 1:
        raise ValueError("Inadyn package recipe is neither the pinned 2.12.0 base nor prepared 2.13.0")

    destination = directory / f"inadyn-{PINNED_VERSION}.tar.xz"
    if destination.exists() and sha256(destination) != record["sha256"]:
        raise ValueError("Existing Inadyn 2.13.0 archive has the wrong SHA-256")
    if not destination.exists():
        shutil.copyfile(archive, destination)

    # The SDK ships Inadyn already extracted and its "all" target never runs
    # extract_test, so the pinned source must be unpacked here.
    prefix = f"inadyn-{PINNED_VERSION}"
    source_dir = directory / prefix
    if not (source_dir / "configure.ac").is_file():
        if source_dir.exists():
            raise ValueError("Incomplete Inadyn 2.13.0 source directory already exists")
        with tarfile.open(destination, "r:xz") as package:
            members = package.getmembers()
            if any(member.name != prefix and not member.name.startswith(prefix + "/") for member in members):
                raise ValueError("Inadyn archive has entries outside inadyn-2.13.0/")
            package.extractall(directory, members=members, filter="data")
        if not (source_dir / "configure.ac").is_file():
            raise ValueError("Extracted Inadyn 2.13.0 source has no configure.ac")
    print(f"Prepared Inadyn {PINNED_VERSION} with SHA-256 {record['sha256']}")
    return record["sha256"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdk", type=Path, help="assembled SDK root containing trunk/")
    parser.add_argument("--source-lock", type=Path,
                        default=Path(__file__).resolve().parents[1] / ".internal/firmware/dependencies/sources.lock.json")
    args = parser.parse_args()
    try:
        prepare(args.sdk, args.source_lock)
    except (OSError, ValueError, KeyError, tarfile.TarError) as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    main()
