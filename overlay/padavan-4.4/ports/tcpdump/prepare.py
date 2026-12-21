#!/usr/bin/env python3
"""Stage and patch the pinned compact tcpdump archive."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import tarfile

VERSION = "4.99.7"
ARCHIVE_HASH = "8be364e28d3b745ef1459b385cd2f4bc0e1ebad7a5d2ebdf70071d6c9b5b9a54"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdk", type=Path)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    if hashlib.sha256(args.archive.read_bytes()).hexdigest() != ARCHIVE_HASH:
        raise SystemExit("Unexpected tcpdump archive checksum")

    package = args.sdk / "trunk/user/tcpdump"
    makefile = package / "Makefile"
    recipe = makefile.read_text()
    old = "SRC_NAME=tcpdump-4.99.4"
    source = package / f"tcpdump-{VERSION}"
    if recipe.splitlines().count(old) != 1 or source.exists():
        raise SystemExit("Expected the pinned tcpdump SDK recipe and an unstaged source tree")

    with tarfile.open(args.archive) as archive:
        archive.extractall(package, filter="data")
    patch = Path(__file__).with_name(f"{VERSION}-padavan-mini.patch").resolve()
    subprocess.run(["patch", "--batch", "--fuzz=0", "-d", str(source),
                    "-p1", "-i", str(patch)], check=True)
    shutil.copyfile(args.archive, package / (source.name + ".tar.gz"))
    makefile.write_text(recipe.replace(old, f"SRC_NAME=tcpdump-{VERSION}", 1))


if __name__ == "__main__":
    main()
