#!/usr/bin/env python3
"""Stage the repository-pinned c-ares and NTFS-3G security releases in a Padavan SDK."""
import argparse
import hashlib
import json
import shutil
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Source record, SDK package directory, top directory of the archive.
SOURCES = (
    ("c-ares-security-update", "trunk/libs/libcares", "c-ares-1.34.9"),
    ("ntfs-3g-security-update", "trunk/user/ntfs-3g", "ntfs-3g-2026.11.30"),
)
CARES_RECIPE = (
    ("SRC_NAME=c-ares-1.32.3\n", "SRC_NAME=c-ares-1.34.9\n"),
    ("/releases/download/cares-1_32_3/", "/releases/download/v1.34.9/"),
    ("\tcmake -DCMAKE_BUILD_TYPE=Release \\\n", "\tcmake -DCMAKE_BUILD_TYPE=Release \\\n\t-DCARES_BUILD_TOOLS=OFF \\\n"),
)


def prepare(sdk, source_lock):
    records = {record["id"]: record for record in json.loads(source_lock.read_text(encoding="utf-8"))["sources"]}
    recipe = sdk / "trunk/libs/libcares/Makefile"
    text = recipe.read_text(encoding="utf-8")
    for old, new in CARES_RECIPE:
        if text.count(old) != 1:
            raise ValueError("Unexpected c-ares package recipe: " + old.strip())
        text = text.replace(old, new)
    pending = []
    for name, directory, top in SOURCES:
        record = records[name]
        archive = source_lock.parent / record["repository_archive"]
        data = archive.read_bytes()
        if len(data) != record["size_bytes"] or hashlib.sha256(data).hexdigest() != record["sha256"]:
            raise ValueError(f"{archive.name} does not match its source record")
        with tarfile.open(archive, "r:gz") as package:
            if any(member.name.split("/", 1)[0] != top for member in package.getmembers()):
                raise ValueError(f"{archive.name} has entries outside {top}/")
        pending.append((archive, sdk / directory))
    recipe.write_text(text, encoding="utf-8", newline="\n")
    # The overlay owns the NTFS-3G recipe; every image recipe installs the same file.
    shutil.copyfile(ROOT / ".internal/firmware/overlay/padavan-4.4/trunk/user/ntfs-3g/Makefile", sdk / "trunk/user/ntfs-3g/Makefile")
    for archive, directory in pending:
        shutil.copyfile(archive, directory / archive.name)
        print(f"Prepared {archive.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdk", type=Path, help="assembled SDK root containing trunk/")
    parser.add_argument("--source-lock", type=Path, default=ROOT / ".internal/firmware/dependencies/sources.lock.json")
    args = parser.parse_args()
    try:
        prepare(args.sdk.resolve(), args.source_lock.resolve())
    except (OSError, ValueError, KeyError, tarfile.TarError) as error:
        raise SystemExit(f"Security source preparation failed: {error}") from error


if __name__ == "__main__":
    main()
