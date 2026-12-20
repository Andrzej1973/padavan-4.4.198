#!/usr/bin/env python3
"""Define the shared httpd process scanner for the Mi Mini WR1200JS stacks.

    add-process-scanner.py <kernel-source>

The WR1200JS status hooks that Mi Mini adopts (USB/IP) declare
`static int wr_process_present(const char *name);`. On WR1200JS the
definition comes from tools/prepare-discovery-status.py, which Mi Mini
does not run because it needs other WR1200JS system-status hooks. This
copies that same function, read from the WR1200JS script so there is one
source, into web_ex.c when it is declared but not defined.
"""

import argparse
import re
from pathlib import Path

DECLARATION = "static int wr_process_present(const char *name);"
SIGNATURE = "static int wr_process_present(const char *name)\n{"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    donor = (Path(__file__).resolve().parents[4] / "tools/prepare-discovery-status.py").read_text(encoding="utf-8")
    match = re.search(re.escape(SIGNATURE) + r".*?\n}\n", donor, re.S)
    if not match or donor.count(SIGNATURE) != 1:
        raise SystemExit("Process scanner not found in prepare-discovery-status.py")
    function = match.group(0).replace("#ifdef WR_DISCOVERY_STATUS_TEST", "#ifdef WR_PROCESS_SCANNER_TEST")
    web = args.source / "trunk/user/httpd/web_ex.c"
    text = web.read_text(encoding="utf-8")
    if DECLARATION not in text or SIGNATURE in text:
        raise SystemExit("Process scanner is not declared, or is already defined")
    for include in ("#include <dirent.h>", "#include <errno.h>"):
        if include not in text:
            raise SystemExit("web_ex.c lacks " + include)
    web.write_text(text.rstrip("\n") + "\n\n/* Shared with WR1200JS (prepare-discovery-status.py). */\n" + function,
                   encoding="utf-8")
    print("Defined wr_process_present for the adopted WR1200JS status hooks")


if __name__ == "__main__":
    main()
