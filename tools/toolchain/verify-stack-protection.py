#!/usr/bin/env python3
"""Verify target stack-protector linkage and a normal execution under QEMU."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prefix", type=Path)
    parser.add_argument("results", type=Path)
    args = parser.parse_args()
    tool = args.prefix / "bin/mipsel-linux-uclibc-gcc"
    sysroot = subprocess.check_output([tool, "-print-sysroot"], text=True).strip()
    source = args.results / "stack-protection-probe.c"
    output = args.results / "stack-protection-probe"
    source.write_text("""int main(void)
{
    volatile char buffer[32];
    buffer[0] = 7;
    return buffer[0] != 7;
}
""")
    subprocess.run([tool, "-O2", "-fstack-protector-strong", source, "-o", output], check=True)
    symbols = subprocess.check_output(["readelf", "--wide", "--dyn-syms", output], text=True)
    for symbol in ("__stack_chk_guard", "__stack_chk_fail"):
        if not any(row.split()[-1].split("@")[0] == symbol
                   for row in symbols.splitlines() if row.split()):
            raise SystemExit(f"Compiler did not emit the expected runtime reference: {symbol}")
    subprocess.run(["qemu-mipsel", "-L", sysroot, output], check=True)
    report = {"mips_runtime_linked": True, "qemu_user_verified": True,
              "probe_sha256": hashlib.sha256(output.read_bytes()).hexdigest()}
    (args.results / "stack-protection.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
