#!/usr/bin/env python3
"""Build a pinned U-Boot source candidate and record its provenance."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


def command(*args, cwd=None, capture=False):
    return subprocess.run(
        args, cwd=cwd, check=True, text=True, capture_output=capture
    ).stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target")
    parser.add_argument("flash_mib", type=int, choices=(4, 8, 16, 32))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", args.target):
        parser.error("Expected a bootloader recipe ID")
    recipe_path = Path(__file__).with_name(f"{args.target}-{args.flash_mib}mib.json")
    if not recipe_path.is_file():
        parser.error(f"No bootloader recipe for {args.target} with {args.flash_mib} MiB flash")
    recipe = json.loads(recipe_path.read_text(encoding="utf-8"))
    if recipe["flash_bytes"] != args.flash_mib * 1024 * 1024:
        raise ValueError("Recipe flash capacity differs from the selected input")
    cross = "mipsel-linux-gnu-"
    with tempfile.TemporaryDirectory() as work:
        source = Path(work)
        command("git", "init", "-q", cwd=source)
        command("git", "fetch", "--depth=1", recipe["source"], recipe["revision"], cwd=source)
        command("git", "checkout", "--detach", "FETCH_HEAD", cwd=source)
        revision = command("git", "rev-parse", "HEAD", cwd=source, capture=True).strip()
        if revision != recipe["revision"]:
            raise ValueError("Unexpected U-Boot source revision")
        tree = source / recipe["directory"]
        config = tree / ".config"
        blob = command("git", "hash-object", ".config", cwd=tree, capture=True).strip()
        if blob != recipe["config_blob"]:
            raise ValueError("Unexpected U-Boot source configuration")
        compiler = command(cross + "gcc", "--version", capture=True).splitlines()[0]
        linker = command(cross + "ld", "--version", capture=True).splitlines()[0]
        # Legacy extern inline headers require GNU89 inline semantics.
        compiler_flag = "-fgnu89-inline"
        make_config = tree / "config.mk"
        make_text = make_config.read_text(encoding="utf-8")
        anchor = "AFLAGS := "
        if make_text.count(anchor) != 1:
            raise ValueError("Unexpected U-Boot compiler flag configuration")
        make_config.write_text(
            make_text.replace(anchor, f"CFLAGS += {compiler_flag}\n{anchor}", 1),
            encoding="utf-8",
        )
        command("make", "-j1", f"CROSS_COMPILE={cross}", "uboot.bin", cwd=tree)
        binary = (tree / "uboot.bin").read_bytes()
        if not 0 < len(binary) <= recipe["max_loader_bytes"]:
            raise ValueError("U-Boot binary exceeds its loader partition budget or is empty")
        elf = (tree / "u-boot").read_bytes()[:20]
        if elf[:6] != b"\x7fELF\x01\x01" or elf[18:20] != b"\x08\x00":
            raise ValueError("Expected a 32-bit little-endian MIPS ELF")
        args.output.mkdir()
        (args.output / "uboot.bin").write_bytes(binary)
        shutil.copyfile(tree / recipe["license_file"], args.output / "COPYING")
        shutil.copyfile(config, args.output / "effective.config")
        (args.output / "manifest.json").write_text(json.dumps({
            **recipe,
            "builder_revision": command("git", "rev-parse", "HEAD", capture=True).strip(),
            "compiler": compiler,
            "compiler_flag": compiler_flag,
            "linker": linker,
            "bytes": len(binary),
            "hardware_verified": False,
        }, indent=2) + "\n", encoding="utf-8")
        checksums = []
        for path in sorted(args.output.iterdir()):
            checksums.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.name}")
        (args.output / "SHA256SUMS").write_text("\n".join(checksums) + "\n", encoding="ascii")


if __name__ == "__main__":
    main()
