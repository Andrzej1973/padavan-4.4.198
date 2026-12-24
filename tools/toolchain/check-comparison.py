#!/usr/bin/env python3
"""Exercise same-toolchain comparison and SSP installer verification."""
import copy
import hashlib
import importlib.util
import json
import tempfile
from pathlib import Path

HERE = Path(__file__).parent


def module(name):
    spec = importlib.util.spec_from_file_location(name, HERE / (name + ".py"))
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


compare = module("compare-images").compare
base = {
    "source_sha": "a" * 40,
    "variant": "ssp",
    "target": "mipsel-linux-uclibc",
    "compiler": "gcc 10.5.0",
    "configs": {"kernel": {"sha256": "1"}},
    "images": {"test.trx": {"sha256": "2", "bytes": 3}},
    "elf_files": {"sbin/rc": {"sha256": "3", "abi": {"class": 1}}},
}
same = copy.deepcopy(base)
assert compare(base, same)["bit_reproducible"]
for field, value in (("source_sha", "b" * 40), ("target", "x86_64"), ("variant", "source")):
    bad = copy.deepcopy(same)
    bad[field] = value
    try:
        compare(base, bad)
    except ValueError:
        pass
    else:
        raise AssertionError("Accepted invalid comparison input " + field)
changed = copy.deepcopy(same)
changed["elf_files"]["sbin/rc"]["abi"] = {"class": 2}
assert not compare(base, changed)["software_comparison_passed"]
changed = copy.deepcopy(same)
changed["images"]["test.trx"]["sha256"] = "4"
result = compare(base, changed)
assert result["software_comparison_passed"] and not result["bit_reproducible"]

installer = module("install-candidate")
with tempfile.TemporaryDirectory(prefix="wr-ssp-toolchain-compare-check-") as temporary:
    archive = Path(temporary) / "mipsel-linux-uclibc-source-candidate.tar.xz"
    archive.write_bytes(b"fixture")
    report = {
        "project_revision": "b029270fd2c2e0eb00b770d34b4237ab76037cc4",
        "relocation_tested": True,
        "qemu_user_verified": True,
        "production_promoted": False,
        "gcc": "10.5.0",
        "libc": "1.0.48",
        "linux_headers": "4.4.198",
        "stack_protection": {"mips_runtime_linked": True, "qemu_user_verified": True},
        "archives": {archive.name: {"sha256": hashlib.sha256(archive.read_bytes()).hexdigest(), "bytes": archive.stat().st_size}},
    }
    installer.validate(report, archive, "b029270fd2c2e0eb00b770d34b4237ab76037cc4")
    for key, value in (("qemu_user_verified", False), ("production_promoted", True), ("project_revision", "bad")):
        bad = copy.deepcopy(report)
        bad[key] = value
        try:
            installer.validate(bad, archive, "b029270fd2c2e0eb00b770d34b4237ab76037cc4")
        except ValueError:
            pass
        else:
            raise AssertionError("Accepted invalid SSP report " + key)

print("PASS same-SSP host comparison, ABI drift rejection and SSP installer/runtime provenance")
