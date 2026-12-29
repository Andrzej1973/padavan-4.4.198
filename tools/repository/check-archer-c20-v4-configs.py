#!/usr/bin/env python3
"""Verify the Archer C20 v4 candidate configurations and optimization policy."""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[2]
reference = root / ".internal/firmware/boards/profiles/reference"
policy = root / ".internal/firmware/overlay/padavan-4.4/scripts/set-userspace-performance.py"
donor = root / ".internal/firmware/overlay/padavan-4.4/trunk/configs/boards/WR1200JS/kernel-4.4.x.config"
selector = "CONFIG_CC_OPTIMIZE_FOR_SIZE="
configs = (
    (reference / "archer-c20-v4.config", "y", "-Os"),
    (reference / "archer-c20-v4-performance.config", "n", "-O2"),
)
common = []
for config, value, flag in configs:
    settings = [line for line in config.read_text().splitlines() if line.startswith("CONFIG_")]
    assert [line for line in settings if line.startswith(selector)] == [selector + value]
    assert len({line.split("=", 1)[0] for line in settings}) == len(settings)
    common.append([line for line in settings if not line.startswith(selector)])

    with tempfile.TemporaryDirectory() as work:
        trunk = Path(work)
        kernel = trunk / "configs/boards/WR1200JS/kernel-4.4.x.config"
        kernel.parent.mkdir(parents=True)
        kernel.write_bytes(donor.read_bytes())
        arch = trunk / "config.arch"
        arch.write_text("UOPT = -Os\nLOPT = -Os\n")
        busybox = trunk / "user/busybox/busybox-1.24.x/Makefile.flags"
        busybox.parent.mkdir(parents=True)
        busybox.write_text("CFLAGS += $(call cc-option,-Os,$(call cc-option,-O2,))\n" * 2)
        subprocess.run([sys.executable, "-B", str(policy), str(trunk), str(config)], check=True)
        expected = selector + "y" if value == "y" else "# CONFIG_CC_OPTIMIZE_FOR_SIZE is not set"
        assert expected in kernel.read_text().splitlines()
        assert arch.read_text().splitlines() == [f"UOPT = {flag}", f"LOPT = {flag}"]
        assert ("-Os" in busybox.read_text()) == (value == "y")

assert common[0] == common[1], "Archer optimization variants differ in firmware settings"
print("PASS: Archer C20 v4 size and performance policies use the same firmware settings")
