#!/usr/bin/env python3
"""Stage pinned USB ModeSwitch sources and selected cellular device rules."""
import argparse
import hashlib
import json
import lzma
from pathlib import Path
import shutil
import subprocess
import tarfile

ROOT = Path(__file__).resolve().parents[1]
# Use exact IDs with unqualified upstream rules. Keep SDK vendor-specific rules.
CELLULAR_IDS = (
    "03f0:0857", "12d1:15ee", "12d1:1f0a", "1410:9030", "1410:b00c",
    "19d2:1421", "2001:ac01", "413c:81d7", "413c:81e0",
)


def payload(record, members):
    path = ROOT / record["repository_archive"]
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != record["sha256"]:
            raise SystemExit(f"USB ModeSwitch archive hash mismatch: {path.name}")
    result = {}
    with tarfile.open(path) as archive:
        for name in members:
            member = archive.getmember(name)
            if not member.isfile() or not member.size:
                raise SystemExit(f"Invalid USB ModeSwitch member: {name}")
            result[name] = archive.extractfile(member).read()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tree", type=Path)
    args = parser.parse_args()
    target = args.tree / "trunk/user/usb-modeswitch"
    makefile = target / "Makefile"
    recipe = makefile.read_text(encoding="utf-8")
    old = "VERS        = 2.6.0"
    if recipe.splitlines().count(old) != 1:
        raise SystemExit("Unexpected SDK USB ModeSwitch recipe")
    records = {record["id"]: record for record in json.loads(
        (ROOT / ".internal/firmware/dependencies/sources.lock.json").read_text(encoding="utf-8"))["sources"]}
    source = records["usb-modeswitch"]
    data = records["usb-modeswitch-data"]
    prefix = f'usb-modeswitch-{source["revision"]}'
    data_prefix = f'usb-modeswitch-data-{data["revision"]}/usb_modeswitch.d'
    files = payload(source, [f"{prefix}/{name}" for name in ("usb_modeswitch.c", "usb_modeswitch.h", "COPYING")])
    rules = payload(data, [f"{data_prefix}/{identifier}" for identifier in CELLULAR_IDS])
    patch_root = ROOT / ".internal/firmware/overlay/padavan-4.4"
    for name in (
        "usb-modem-wdm-interface.patch.xz",
        "usb-modem-bound-internet-probe.patch.xz",
        "usb-modem-wan-failover.patch.xz",
        "usb-modem-wan-failover-web.patch.xz",
        "usb-modem-pppoe-failback.patch.xz",
    ):
        subprocess.run(
            ["patch", "-p1", "--fuzz=0", "--batch", "--forward"],
            input=lzma.decompress((patch_root / name).read_bytes()), cwd=args.tree, check=True,
        )
    rc_dir = args.tree / "trunk/user/rc"
    rc_makefile = rc_dir / "Makefile"
    rc_recipe = rc_makefile.read_text(encoding="utf-8")
    marker = "romfs:\n"
    if rc_recipe.count(marker) != 1:
        raise SystemExit("Unexpected SDK rc install target")
    install = "\t$(ROMFSINST) -p +x usb-wan-probe-lease.sh /usr/bin/usb-wan-probe-lease.sh\n"
    for action in ("up", "down"):
        install += f"\t$(ROMFSINST) -s usb-wan-probe-lease.sh /usr/bin/usb-wan-probe-ppp-{action}\n"
    shutil.copyfile(patch_root / "usb-wan-probe-lease.sh", rc_dir / "usb-wan-probe-lease.sh")
    rc_makefile.write_text(rc_recipe.replace(marker, marker + install), encoding="utf-8")

    rules_dir = target / "usb_modeswitch.d"
    added = 0
    for member, content in rules.items():
        name = Path(member).name.replace(":", "_")
        if not any(rules_dir.glob(name + "*")):
            (rules_dir / name).write_bytes(content)
            added += 1
    for member, content in files.items():
        (target / Path(member).name).write_bytes(content)
    makefile.write_text(recipe.replace(old, f'VERS        = {source["revision"]}'), encoding="utf-8")
    print(f'USB ModeSwitch {source["revision"]}: added {added} cellular switching rules')


if __name__ == "__main__":
    main()
