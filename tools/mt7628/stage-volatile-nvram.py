#!/usr/bin/env python3
"""Stage the SDK NVRAM ioctl ABI with RAM-only storage for the 4C probe."""

import re
import sys
from pathlib import Path


driver = Path(sys.argv[1]) / "drivers/nvram/nvram_linux.c"
source = driver.read_text()
commit = re.compile(r'^nvram_commit\(void\)\n\{.*?^\}', re.M | re.S)
source, count = commit.subn(
    lambda _: "nvram_commit(void)\n{\n\treturn -EROFS;\n}", source
)
if count != 1:
    raise SystemExit("Unexpected SDK NVRAM commit path")

load = re.compile(
    r'^\t/\* Initialize hash table \*/\n\theader = kzalloc\(NVRAM_SPACE, GFP_KERNEL\);'
    r'.*?(?=^\t/\* Register char device \*/)',
    re.M | re.S,
)
source, count = load.subn(
    lambda _: "\t/* The empty table is backed only by RAM on this probe. */\n\n",
    source,
)
if count != 1:
    raise SystemExit("Unexpected SDK NVRAM load path")

begin = source.index("dev_nvram_init(void)")
prefix, init = source[:begin], source[begin:]
start = init.index('\tistatus = "MTD is empty";')
end = init.index('\n\tprintk("ASUS NVRAM', start)
init = init[:start] + '\tistatus = "volatile RAM only";\n' + init[end:]
init = init.replace("int ret, check_res = 1;", "int ret;", 1)
init = init.replace("\tstruct nvram_header *header;\n", "", 1)

source = prefix + init
if re.search(r'\bra_mtd_(read|write)_nm\s*\(', source):
    raise SystemExit("Unexpected NVRAM flash access remains in the probe driver")
driver.write_text(source)
