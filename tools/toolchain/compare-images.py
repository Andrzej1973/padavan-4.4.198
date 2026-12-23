#!/usr/bin/env python3
"""Compare exact-source firmware builds using the same pinned SSP toolchain."""
import json
import sys
from pathlib import Path


def compare(a, b):
    if a.get("source_sha") != b.get("source_sha"):
        raise ValueError("Different firmware source revisions")
    if (a.get("variant"), b.get("variant")) != ("ssp", "ssp"):
        raise ValueError("Both builds must use the pinned SSP toolchain")
    if a.get("target") != b.get("target") or a.get("target") != "mipsel-linux-uclibc":
        raise ValueError("Different target ABI")
    configs_a = {name: value.get("sha256") for name, value in a.get("configs", {}).items()}
    configs_b = {name: value.get("sha256") for name, value in b.get("configs", {}).items()}
    config_equal = configs_a == configs_b
    elf_a, elf_b = a.get("elf_files", {}), b.get("elf_files", {})
    missing = sorted(set(elf_a) - set(elf_b))
    added = sorted(set(elf_b) - set(elf_a))
    abi_changed = sorted(name for name in set(elf_a) & set(elf_b)
                         if elf_a[name].get("abi") != elf_b[name].get("abi"))
    changed_elf = sorted(name for name in set(elf_a) & set(elf_b)
                         if elf_a[name].get("sha256") != elf_b[name].get("sha256"))
    images_equal = a.get("images") == b.get("images")
    return {
        "source_sha": a["source_sha"],
        "toolchain": "toolchain-source-ssp-v1",
        "config_equal": config_equal,
        "images_equal": images_equal,
        "missing_elf": missing,
        "added_elf": added,
        "abi_changed": abi_changed,
        "changed_elf": changed_elf,
        "software_comparison_passed": config_equal and not missing and not added and not abi_changed,
        "bit_reproducible": config_equal and images_equal and not missing and not added and not abi_changed and not changed_elf,
        "runtime_verified": False,
        "production_promoted": False,
    }


if __name__ == "__main__":
    a = json.loads(Path(sys.argv[1]).read_text())
    b = json.loads(Path(sys.argv[2]).read_text())
    result = compare(a, b)
    Path(sys.argv[3]).write_text(json.dumps(result, indent=2) + "\n")
    if not result["software_comparison_passed"]:
        raise SystemExit("Firmware config/ELF ABI drift across identical SSP inputs")
    print("PASS identical SSP compiler, config and ELF ABI comparison; runtime remains unverified")
