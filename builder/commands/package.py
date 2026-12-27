#!/usr/bin/env python3
"""Verify the recipe ZIP and package the profiles selected in Builder."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cli"))
from catalog import catalog, select

BUILDER_VERSION = "0.1.0"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def package(staging, output, selection, revision):
    receipt = json.loads((staging / "release.json").read_text(encoding="utf-8"))
    archive_name = receipt["archive"]
    if Path(archive_name).name != archive_name or not archive_name.endswith(".zip"):
        raise ValueError("Invalid archive name in the build receipt")
    source = staging / archive_name
    if receipt["revision"] != revision or sha256(source.read_bytes()) != receipt["archive_sha256"]:
        raise ValueError("Recipe archive differs from the build receipt or source revision")

    profile = selection["profile"]
    profiles = selection["profiles"] if profile == "All" else [profile]
    with zipfile.ZipFile(source) as archive:
        files = {}
        for entry in archive.infolist():
            if entry.is_dir():
                continue
            name = entry.filename
            path = PurePosixPath(name)
            if path.is_absolute() or ".." in path.parts or path.as_posix() != name or "\\" in name:
                raise ValueError(f"Unsafe archive entry {name}")
            if name in files:
                raise ValueError(f"Duplicate archive entry {name}")
            files[name] = archive.read(entry)
    for line in files.pop("SHA256SUMS").decode("utf-8").splitlines():
        digest, name = line.split(None, 1)
        if name not in files or sha256(files[name]) != digest:
            raise ValueError(f"Recipe checksum failed for {name}")

    images = {}
    for selected in profiles:
        image, = (name for name in files if name.startswith(selected + "/") and name.endswith(".trx"))
        digest = sha256(files[image])
        if receipt["trx_sha256"][selected] != digest:
            raise ValueError(f"TRX checksum failed for {selected}")
        images[selected] = {"path": image, "sha256": digest, "verification": "passed in recipe"}
    files = {name: data for name, data in files.items()
             if name in ("Instructions.md",) or name.split("/", 1)[0] in ("Notices", *profiles)}
    files["manifest.json"] = (json.dumps({
        "builder": "Padavan Classic Builder", "builder_version": BUILDER_VERSION,
        "firmware_revision": revision, "build": receipt["build"],
        "model": selection["model"], "product": selection["product"],
        "toolchain": receipt["toolchain_release"],
        "toolchain_sha256": receipt["toolchain_archive_sha256"], "images": images,
    }, indent=2) + "\n").encode()
    files["README.md"] = (
        f"# {selection['model']}\n\n"
        f"Profiles: {', '.join(profiles)}.\n\n"
        "Read Instructions.md or the instructions in the profile folder before installation.\n"
        "Verify all entries in SHA256SUMS. See manifest.json for build provenance.\n"
        "NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE.\n"
    ).encode()
    files["SHA256SUMS"] = "".join(f"{sha256(data)}  {name}\n" for name, data in sorted(files.items())).encode()
    output.mkdir(parents=True, exist_ok=True)
    target = output / f"{selection['product']}-Classic-{profile}-build{receipt['build']}.zip"
    with zipfile.ZipFile(target, "x", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(files.items()):
            entry = zipfile.ZipInfo(name)
            archive.writestr(entry, data, compress_type=zipfile.ZIP_DEFLATED)
    print(f"{target.name}: {sha256(target.read_bytes())}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("staging", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("model")
    parser.add_argument("profile")
    parser.add_argument("revision")
    args = parser.parse_args()
    package(args.staging, args.output, select(catalog(), args.model, args.profile), args.revision)


if __name__ == "__main__":
    main()
