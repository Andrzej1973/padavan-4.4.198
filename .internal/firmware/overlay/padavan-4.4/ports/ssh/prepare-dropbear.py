#!/usr/bin/env python3
"""Stage the pinned Dropbear update in an SDK tree."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess

VERSION = "2026.95"
ARCHIVE_SHA256 = "931b8ed5e8f5493951af656bf0e52164e7cc49a073f8942fabb580472680ad36"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdk", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    digest = hashlib.sha256()
    with args.archive.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != ARCHIVE_SHA256:
        raise SystemExit("Dropbear source archive checksum mismatch")

    trunk = args.sdk / "trunk"
    products = {"WR1200JS", "MI-MINI", "MI-4", "RT-AC1200GU", "SNR-ME1", "MI-R3Gv2"}
    selectors = [line for line in args.config.read_text().splitlines()
                 if line.startswith("CONFIG_FIRMWARE_PRODUCT_ID=")]
    if len(selectors) != 1 or selectors[0] not in {f'CONFIG_FIRMWARE_PRODUCT_ID="{name}"' for name in products}:
        raise SystemExit("Dropbear update requires a supported board profile")

    package = trunk / "user/dropbear"
    recipe = package / "Makefile"
    text = recipe.read_text()
    old = "SRC_NAME=dropbear-2024.85"
    patch_file = package / "001-firmware-specific.patch"
    if text.count(old) != 1 or not patch_file.is_file():
        raise SystemExit("Unexpected SDK Dropbear recipe")
    shutil.copyfile(args.archive, package / f"dropbear-{VERSION}.tar.bz2")
    shutil.copyfile(Path(__file__).with_name(f"dropbear-{VERSION}-firmware.patch"), patch_file)
    recipe.write_text(text.replace(old, f"SRC_NAME=dropbear-{VERSION}", 1))
    subprocess.run(["make", "-C", str(package), "extract_test"], check=True)
    if not (package / f"dropbear-{VERSION}/configure.ac").is_file():
        raise SystemExit("Dropbear source was not extracted")


if __name__ == "__main__":
    main()
