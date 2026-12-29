#!/usr/bin/env python3
"""Update the pinned SDK kernel from Linux 4.4.198 to 4.4.302.

    prepare-linux-4.4.302.py SDK_CHECKOUT

The patch and the resolved conflicts are described in
.internal/firmware/overlay/padavan-4.4/ports/linux-4.4.302/README.md. Run it on the untouched SDK
checkout, before any other preparation step.
"""
import hashlib
import lzma
import re
import subprocess
import sys
from pathlib import Path

PATCH = Path(__file__).resolve().parents[1] / ".internal/firmware/overlay/padavan-4.4/ports/linux-4.4.302/update.patch.xz"
SHA256 = "5fecf2ff6d86c4b1f1fb5f0f8b47b645ee0897c3e0af792ea07d26f9933d4163"


def replace_once(path, old, new):
    text = path.read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise SystemExit(f"{path.name}: expected one {old.strip()!r}, found {text.count(old)}")
    path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")


def release(kernel):
    fields = dict(re.findall(r"^(VERSION|PATCHLEVEL|SUBLEVEL) = (\d+)$",
                             (kernel / "Makefile").read_text(encoding="utf-8"), re.M))
    return ".".join(fields[name] for name in ("VERSION", "PATCHLEVEL", "SUBLEVEL"))


def main(sdk):
    kernel = sdk / "trunk/linux-4.4.x"
    if release(kernel) != "4.4.198":
        raise SystemExit(f"Expected the SDK kernel 4.4.198, found {release(kernel)}")
    packed = PATCH.read_bytes()
    if hashlib.sha256(packed).hexdigest() != SHA256:
        raise SystemExit("The kernel update patch differs from its recorded SHA-256")
    # git apply changes nothing unless every hunk applies.
    subprocess.run(["git", "-C", str(sdk), "apply", "--whitespace=nowarn", "--directory=trunk/linux-4.4.x", "-"],
                   input=lzma.decompress(packed), check=True)
    if release(kernel) != "4.4.302":
        raise SystemExit(f"The updated kernel reports {release(kernel)}")
    # The image name and the firmware version page show 4.4.<this value>.
    replace_once(sdk / "trunk/versions.inc", "FIRMWARE_ROOTFS_VER=198.9\n", "FIRMWARE_ROOTFS_VER=302.9\n")
    print("Kernel updated to Linux 4.4.302")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(Path(sys.argv[1]))
