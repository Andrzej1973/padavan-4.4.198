#!/usr/bin/env python3
"""Build a pinned U-Boot source candidate and record its provenance."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
from urllib.request import urlopen


def command(*args, cwd=None, capture=False):
    return subprocess.run(
        args, cwd=cwd, check=True, text=True, capture_output=capture
    ).stdout


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def extract_archive_source(recipe, archive_path, destination):
    """Verify a pinned vendor archive and extract only its U-Boot subtree."""
    expected_hash = recipe["archive_sha256"]
    if not re.fullmatch(r"[0-9a-f]{64}", expected_hash):
        raise ValueError("U-Boot archive recipe needs a lowercase SHA-256")
    if sha256_file(archive_path) != expected_hash:
        raise ValueError("Unexpected U-Boot source archive SHA-256")

    prefix = recipe["directory"].strip("/")
    prefix_path = Path(prefix)
    if prefix_path.is_absolute() or ".." in prefix_path.parts:
        raise ValueError("U-Boot source directory must stay inside the archive")

    with tarfile.open(archive_path, "r:gz") as source:
        members = [
            member for member in source.getmembers()
            if member.name == prefix or member.name.startswith(prefix + "/")
        ]
        if not members:
            raise ValueError("Pinned U-Boot subtree is missing from the archive")
        # The GitHub runner uses Python 3.12; the data filter rejects unsafe
        # paths and links before any archive member is written.
        source.extractall(destination, members=members, filter="data")

    tree = (destination / prefix).resolve()
    if not tree.is_relative_to(destination.resolve()):
        raise ValueError("Extracted U-Boot directory escaped the build workspace")
    # Make reads .config and the C code reads autoconf.h. An archive can hold the
    # files of another board under these names, so the recipe pins every one.
    for name, pinned in recipe["config_files"].items():
        source = tree / pinned["source"]
        if not source.is_file() or sha256_file(source) != pinned["sha256"]:
            raise ValueError(f"Unexpected U-Boot configuration file {pinned['source']}")
        shutil.copyfile(source, tree / name)
    return tree


def prepare_source(recipe, workspace):
    source_type = recipe.get("source_type", "git")
    if source_type == "git":
        command("git", "init", "-q", cwd=workspace)
        command("git", "fetch", "--depth=1", recipe["source"], recipe["revision"], cwd=workspace)
        command("git", "checkout", "--detach", "FETCH_HEAD", cwd=workspace)
        revision = command("git", "rev-parse", "HEAD", cwd=workspace, capture=True).strip()
        if revision != recipe["revision"]:
            raise ValueError("Unexpected U-Boot source revision")
        tree = workspace / recipe["directory"]
        config = tree / ".config"
        blob = command("git", "hash-object", ".config", cwd=tree, capture=True).strip()
        if blob != recipe["config_blob"]:
            raise ValueError("Unexpected U-Boot source configuration")
        return tree, config, revision

    if source_type == "archive":
        url = recipe["archive_url"]
        if not url.startswith("https://"):
            raise ValueError("U-Boot source archives must use HTTPS")
        archive_path = workspace / "source.tar.gz"
        with urlopen(url, timeout=120) as response, archive_path.open("wb") as output:
            shutil.copyfileobj(response, output)
        expected_bytes = recipe.get("archive_bytes")
        if expected_bytes is not None and archive_path.stat().st_size != expected_bytes:
            raise ValueError("Unexpected U-Boot source archive size")
        tree = extract_archive_source(recipe, archive_path, workspace)
        return tree, tree / ".config", f"sha256:{recipe['archive_sha256']}"

    raise ValueError(f"Unsupported U-Boot source type: {source_type}")


def apply_patch(recipe, recipe_path, tree):
    """Apply the reviewed board patch of a recipe to its pinned source."""
    if "patch" not in recipe:
        return
    patch = recipe_path.with_name(recipe["patch"])
    if sha256_file(patch) != recipe["patch_sha256"]:
        raise ValueError("Unexpected U-Boot board patch SHA-256")
    command("patch", "-p1", "--fuzz=0", "--forward", "--batch", "-i", str(patch.resolve()), cwd=tree)


def check_strings(recipe, binary):
    """The loader is stored uncompressed, so its messages show which code was built."""
    for text in recipe.get("required_strings", []):
        if text.encode("ascii") not in binary:
            raise ValueError(f"U-Boot binary lacks {text!r}")
    for text in recipe.get("forbidden_strings", []):
        if text.encode("ascii") in binary:
            raise ValueError(f"U-Boot binary contains {text!r}")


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
        workspace = Path(work)
        tree, config, revision = prepare_source(recipe, workspace)
        apply_patch(recipe, recipe_path, tree)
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
        check_strings(recipe, binary)
        elf = (tree / "u-boot").read_bytes()[:20]
        if elf[:6] != b"\x7fELF\x01\x01" or elf[18:20] != b"\x08\x00":
            raise ValueError("Expected a 32-bit little-endian MIPS ELF")
        args.output.mkdir()
        (args.output / "uboot.bin").write_bytes(binary)
        shutil.copyfile(tree / recipe["license_file"], args.output / "COPYING")
        shutil.copyfile(config, args.output / "effective.config")
        (args.output / "manifest.json").write_text(json.dumps({
            **recipe,
            "resolved_source_revision": revision,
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
