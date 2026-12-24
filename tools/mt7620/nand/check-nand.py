#!/usr/bin/env python3
"""Compile the bad block code of the prepared NAND driver with a simulated chip and run it.

    check-nand.py <folder with ralink_nand.c and ralink_nand.h>
"""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

driver, header = ((Path(sys.argv[1]) / name).read_text(encoding="utf-8") for name in ("ralink_nand.c", "ralink_nand.h"))
functions = driver[driver.index("static void nand_release_device("):driver.index("static struct nand_ecclayout ra_oob_layout")]
functions = functions[:functions.rindex("/***")]
header = re.sub(r"(?m)^#include .*$", "", header)
test = Path(__file__).with_name("check-nand.c").read_text(encoding="utf-8")
with tempfile.TemporaryDirectory() as temporary:
    source, program = Path(temporary, "check.c"), Path(temporary, "check")
    source.write_text(test.replace("\nHEADER\n", "\n" + header + "\n").replace("\nDRIVER\n", "\n" + functions + "\n"), encoding="utf-8")
    subprocess.run(["gcc", "-std=gnu11", "-O2", "-fsanitize=address,undefined", "-fno-sanitize-recover=undefined",
                    "-fno-sanitize=shift", "-w", str(source), "-o", str(program)], check=True)
    subprocess.run([str(program)], check=True, timeout=120)
