#!/usr/bin/env python3
"""Bind and syntax-check the active image checks for every recipient."""
import subprocess
import sys

from registry import BOARDS, ROOT, board

sys.path.insert(0, str(ROOT / ".internal/build-engine/prepare"))
from recipient_recipe import VERIFY, WORKFLOW, bind_checks, load_steps, named, preparation

recipe = load_steps(WORKFLOW.read_text(encoding="utf-8"))
for product in BOARDS:
    target = board(product)
    plan = preparation(recipe, target["linux"])
    assert sum(step["run"].count("tools/prepare-usb-media-kernel.py") for step in plan) == 1, product
    for name in VERIFY:
        if target["soc"] == "MT7620" and name == "Record effective WAN switch topology":
            continue
        step = bind_checks(named(recipe, name), target)
        if not target["usb_ports"] and name == "Verify compiled WR1200JS firmware":
            assert "for utility in e2fsck mke2fs dosfsck;" in step["run"], product
            assert "test ! -e \"trunk/romfs/sbin/$utility\"" in step["run"], product
        subprocess.run(["bash", "-n"], input=step["run"], text=True, check=True)

# Every SoC family runs its own kernel comparison, and only that one.
source = (ROOT / ".internal/build-engine/compile/recipient.sh").read_text(encoding="utf-8")
assert "tools/prepare-usb-media-kernel.py" not in source
assert source.index("# Classic USB media policy") < source.index('make -C "$trunk" config')
start = source.index('\nif [ "$soc" = MT7620 ]; then\n  python3 tools/mt7620/kernel.py')
block = source[start:source.index('\nif [ "${RECIPIENT_PREPARE_ONLY', start)]
for soc, checker in {"MT7620": "tools/mt7620/kernel.py", "RT3883": "tools/rt3883/kernel.py",
                     "MT7621": "tools/recipient/check-kernel.py"}.items():
    configs = ("rt-n56u", "wr1200js") if soc == "RT3883" else ("wr1200js",)
    for config in configs:
        stubs = (
            f"soc={soc} board=x profile=x output=x trunk=x kernel=x sdk=x dtb=x\n"
            f'get() {{ if [ "$1" = config ]; then echo ".internal/firmware/boards/profiles/{config}.config"; else echo False; fi; }}\n'
            'fdtget() { echo okay; }\n'
            'python3() { echo "$1"; for arg in "$@"; do if [ "$arg" = --optimize-for-size ]; then echo "$arg"; fi; done; }\n'
        )
        expected = [checker]
        if soc == "RT3883" and "CONFIG_CC_OPTIMIZE_FOR_SIZE=y" in (
            ROOT / f".internal/firmware/boards/profiles/{config}.config"
        ).read_text(encoding="utf-8").splitlines():
            expected.append("--optimize-for-size")
        called = subprocess.run(
            ["bash", "-eu"], cwd=ROOT, input=stubs + block, text=True,
            check=True, stdout=subprocess.PIPE,
        ).stdout.split()
        assert called == expected, (soc, config, called)

print(f"PASS: bound image checks for all {len(BOARDS)} recipient boards")
