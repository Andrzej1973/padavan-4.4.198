#!/usr/bin/env python3
"""Replace the SDK MiniUPnPd 2.3.6 with the repository-pinned 2.3.14 and its reconciled patch."""
import argparse
import hashlib
import json
import shutil
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORT = ROOT / ".internal/firmware/overlay/padavan-4.4/ports/miniupnpd"
TOP = "miniupnpd-2.3.14"
# 2.3.6 forwarded ports behind a provider NAT through SDK patches; 2.3.9 made it an option.
OLD = '\t\t"ext_ifname=%s\\n"\n\t\t"listening_ip=%s\\n"\n'
NEW = '\t\t"ext_ifname=%s\\n"\n\t\t"ext_allow_private_ipv4=yes\\n"\n\t\t"listening_ip=%s\\n"\n'


def prepare(sdk, source_lock):
    record, = (item for item in json.loads(source_lock.read_text(encoding="utf-8"))["sources"]
               if item["id"] == "miniupnpd-update")
    archive = source_lock.parent / record["repository_archive"]
    data = archive.read_bytes()
    if len(data) != record["size_bytes"] or hashlib.sha256(data).hexdigest() != record["sha256"]:
        raise ValueError(f"{archive.name} does not match its source record")
    with tarfile.open(archive, "r:gz") as package:
        if any(member.name.split("/", 1)[0] != TOP for member in package.getmembers()):
            raise ValueError(f"{archive.name} has entries outside {TOP}/")
    package = sdk / "trunk/user/miniupnpd"
    if "SRC_NAME=miniupnpd-2.3.6\n" not in (package / "Makefile").read_text(encoding="utf-8"):
        raise ValueError("Unexpected SDK MiniUPnPd package")
    source = sdk / "trunk/user/rc/services_ex.c"
    text = source.read_text(encoding="utf-8")
    if text.count(OLD) != 1:
        raise ValueError("Unexpected MiniUPnPd configuration in rc")
    source.write_text(text.replace(OLD, NEW), encoding="utf-8", newline="\n")
    for path in (PORT / "Makefile", PORT / "padavan.patch", archive):
        shutil.copyfile(path, package / path.name)
    print(f"Prepared {archive.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdk", type=Path, help="assembled SDK root containing trunk/")
    parser.add_argument("--source-lock", type=Path, default=ROOT / ".internal/firmware/dependencies/sources.lock.json")
    args = parser.parse_args()
    try:
        prepare(args.sdk.resolve(), args.source_lock.resolve())
    except (OSError, ValueError, KeyError, tarfile.TarError) as error:
        raise SystemExit(f"MiniUPnPd preparation failed: {error}") from error


if __name__ == "__main__":
    main()
