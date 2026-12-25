#!/usr/bin/env python3
"""Check that the image's kernel modules can link to the kernel built with them.

    check-kernel-modules.py TRUNK RELEASE [--report FILE]

Every module must be a MIPS ELF with the vermagic of RELEASE, and depmod must
resolve every symbol against System.map and the other modules. This is a static
check; it does not load a module.
"""
import argparse
import json
import re
import subprocess
from pathlib import Path


def run(*command):
    return subprocess.run([str(item) for item in command], capture_output=True, text=True, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("trunk", type=Path)
    parser.add_argument("release")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    romfs = args.trunk / "romfs"
    found = sorted(path.name for path in (romfs / "lib/modules").iterdir())
    if found != [args.release]:
        raise SystemExit(f"Expected modules of {args.release} only, found {found}")
    modules = sorted((romfs / "lib/modules" / args.release).rglob("*.ko"))
    if not modules:
        raise SystemExit("The image has no kernel modules")
    errors, vermagics = [], set()
    for module in modules:
        vermagic = run("modinfo", "-F", "vermagic", module).stdout.strip()
        vermagics.add(vermagic)
        if vermagic.split(" ")[0] != args.release or "MIPS" not in vermagic:
            errors.append(f"{module.name}: vermagic {vermagic!r}")
        if not re.search(r"Machine:.*MIPS", run("readelf", "-h", module).stdout):
            errors.append(f"{module.name}: not a MIPS ELF")
    if len(vermagics) != 1:
        errors.append(f"Different vermagic strings: {sorted(vermagics)}")
    result = run("depmod", "-n", "-e", "-F", args.trunk / "linux-4.4.x/System.map",
                 "-b", romfs.resolve(), args.release)
    # The SDK does not install the module order lists; they do not affect symbols.
    lists = re.compile(r"depmod: WARNING: could not open modules\.(order|builtin|builtin\.modinfo) at ")
    errors += [line for line in result.stderr.splitlines() if line.strip() and not lists.match(line)]
    if args.report:
        args.report.write_text(json.dumps({"release": args.release, "modules": [m.name for m in modules],
                                           "vermagic": sorted(vermagics), "errors": errors}, indent=2) + "\n")
    if errors:
        raise SystemExit("Kernel module check failed:\n" + "\n".join(errors))
    print(f"PASS {len(modules)} modules link to Linux {args.release}: {vermagics.pop()}")


if __name__ == "__main__":
    main()
