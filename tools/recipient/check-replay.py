#!/usr/bin/env python3
"""Bind and syntax-check the active image checks for every recipient."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from registry import BUILDABLE, ROOT, board

sys.path.insert(0, str(ROOT / ".internal/build-engine/prepare"))
from recipient_recipe import VERIFY, WORKFLOW, bind_checks, load_steps, named, preparation, profile_config

recipe = load_steps(WORKFLOW.read_text(encoding="utf-8"))
for product in BUILDABLE:
    target = board(product)
    plan = preparation(recipe, target["linux"])
    assert sum(step["run"].count("tools/prepare-usb-media-kernel.py") for step in plan) == 1, product
    for name in VERIFY:
        if target["soc"] in ("MT7620", "MT7628") and name == "Record effective WAN switch topology":
            continue
        step = bind_checks(named(recipe, name), target)
        if not target["usb_ports"] and name == "Verify compiled WR1200JS firmware":
            source_script = named(recipe, name)["run"]
            assert "if grep -Eq '^CONFIG_FIRMWARE_ENABLE_USB=(y|m)$' trunk/.config; then" in step["run"], product
            assert not any(
                line.strip() == "grep -q '^CONFIG_FIRMWARE_ENABLE_USB=y$' trunk/.config"
                for line in step["run"].splitlines()
            ), product
            usb_guards = [
                line.strip() for line in source_script.splitlines()
                if line.strip().startswith("if ci_grep")
                and "CONFIG_FIRMWARE_ENABLE_USB=y" in line
            ]
            assert usb_guards, product
            for guard in usb_guards:
                assert step["run"].count(guard) == source_script.count(guard), (product, guard)
            for check in (
                "grep -q '^CONFIG_USB_STORAGE=m$' trunk/linux-4.4.x/.config",
                "grep -q '^CONFIG_USB_XHCI_MTK=m$' trunk/linux-4.4.x/.config",
                "grep -q '^CONFIG_EXT4_FS=m$' trunk/linux-4.4.x/.config",
                "grep -q '^CONFIG_VFAT_FS=m$' trunk/linux-4.4.x/.config",
                "grep -q '^CONFIG_EXFAT_FS=m$' trunk/linux-4.4.x/.config",
            ):
                assert step["run"].count(check) == source_script.count(check) > 0, (product, check)
        subprocess.run(["bash", "-n"], input=step["run"], text=True, check=True)

# Exercise the compiled-image USB gates against the effective R3Gv2 profiles.
target = board("MI-R3Gv2")
compiled = named(recipe, "Verify compiled WR1200JS firmware")
bound = bind_checks(compiled, target)["run"]
reject_usb = re.search(
    r"^(?P<indent> *)if grep -Eq '\^CONFIG_FIRMWARE_ENABLE_USB=\(y\|m\)\$'.*?\n(?P=indent)fi$",
    bound, re.MULTILINE | re.DOTALL,
)
storage_gate = re.search(
    r"^(?P<indent> *)if ci_grep -qx 'CONFIG_FIRMWARE_ENABLE_USB=y' trunk/\.config; then\n"
    r" +grep -q '\^CONFIG_USB_STORAGE=m\$'.*?\n(?P=indent)fi$",
    bound, re.MULTILINE | re.DOTALL,
)
assert reject_usb and storage_gate, "Missing R3Gv2 USB gates"

with tempfile.TemporaryDirectory() as work:
    trunk = Path(work) / "trunk"
    trunk.mkdir()
    config = trunk / ".config"
    gates = f"ci_grep() {{ grep \"$@\"; }}\n{reject_usb[0]}\n{storage_gate[0]}\n"
    for profile in ("Standard", "SQM", "IoT"):
        config.write_text(profile_config(target, profile), encoding="utf-8")
        # There is deliberately no USB kernel configuration or module tree.
        subprocess.run(["bash", "-e"], input=gates, text=True, cwd=work, check=True)
    for value in ("y", "m"):
        config.write_text(f"CONFIG_FIRMWARE_ENABLE_USB={value}\n", encoding="utf-8")
        result = subprocess.run(
            ["bash", "-e"], input=gates, text=True, cwd=work, capture_output=True,
        )
        assert result.returncode == 1 and "Board has no USB ports" in result.stderr, result
    config.write_text("CONFIG_FIRMWARE_ENABLE_USB=y\n", encoding="utf-8")
    result = subprocess.run(
        ["bash", "-e"], input=f"ci_grep() {{ grep \"$@\"; }}\n{storage_gate[0]}\n",
        text=True, cwd=work, capture_output=True,
    )
    assert result.returncode != 0 and "linux-4.4.x/.config" in result.stderr, result

# One MT7615D module replaces both donor radios in the image checks.
target = board("K2P")
bound = bind_checks(compiled, target)["run"]
assert "for radio in; do" in bound and "verify-wifi-kvr-image.py . --model K2P" in bound
capacity = bind_checks(named(recipe, "Verify station capacities from compiled radio flags"), target)["run"]
assert "--first-radio mt7615 --second-radio none" in capacity

# An MT7620N board has neither the MT7612E module nor its checks.
target = board("RT-N14U")
bound = bind_checks(compiled, target)["run"]
assert "for radio in; do" in bound and "verify-wifi-5g-wnm-image.py" not in bound
assert "verify-ui-image.py trunk/romfs --single-radio" in bound
capacity = bind_checks(named(recipe, "Verify station capacities from compiled radio flags"), target)["run"]
assert "--first-radio mi-mini --second-radio none" in capacity

# Profile selection changes SQM without restoring unrelated service defaults.
with tempfile.TemporaryDirectory(dir=ROOT / ".internal/firmware/boards/custom") as work:
    config = Path(work) / "firmware.config"
    target = {**board("MI-MINI"), "config": config, "profiles": ["Standard", "SQM", "IoT"]}
    original = ('CONFIG_FIRMWARE_PRODUCT_ID="MI-MINI"\n'
                'CONFIG_FIRMWARE_ENABLE_USB=y\nCONFIG_FIRMWARE_INCLUDE_SQM=y\n'
                'CONFIG_FIRMWARE_INCLUDE_QOS=y\nCONFIG_FIRMWARE_INCLUDE_IMQ=y\n'
                'CONFIG_FIRMWARE_INCLUDE_IFB=y\nCONFIG_FIRMWARE_INCLUDE_IPERF3=n\n')
    config.write_text(original, encoding="utf-8")
    for profile, value in (("Standard", "n"), ("SQM", "y"), ("IoT", "n")):
        result = profile_config(target, profile)
        assert f"CONFIG_FIRMWARE_INCLUDE_SQM={value}\n" in result
        assert "CONFIG_FIRMWARE_INCLUDE_IPERF3=n\n" in result
        assert config.read_text(encoding="utf-8") == original
    for text, profile, diagnostic in (
        (original + "CONFIG_FIRMWARE_INCLUDE_SQM=n\n", "Standard", "CONFIG_FIRMWARE_INCLUDE_SQM"),
        (original.replace('="MI-MINI"', '="OTHER"'), "Standard", "CONFIG_FIRMWARE_PRODUCT_ID"),
        (original.replace("ENABLE_USB=y", "ENABLE_USB=n"), "Standard", "CONFIG_FIRMWARE_ENABLE_USB"),
        (original + "CONFIG_FIRMWARE_INCLUDE_IPERF3=n\n", "Standard", "duplicate selector CONFIG_FIRMWARE_INCLUDE_IPERF3"),
        (original.replace("IPERF3=n", "IPERF3=off"), "Standard", "CONFIG_FIRMWARE_INCLUDE_IPERF3 requires y or n"),
        (original, "Unsupported", "does not support profile Unsupported"),
    ):
        config.write_text(text, encoding="utf-8")
        try:
            profile_config(target, profile)
        except SystemExit as error:
            assert diagnostic in str(error)
        else:
            raise AssertionError(f"Invalid profile input accepted: {diagnostic}")
    config.write_text('CONFIG_FIRMWARE_ENABLE_USB=y\nCONFIG_FIRMWARE_INCLUDE_SQM=n\nCONFIG_FIRMWARE_PRODUCT_ID="MI-MINI"', encoding="utf-8")
    assert 'CONFIG_FIRMWARE_PRODUCT_ID="WR1200JS"\n' in profile_config(target, "Standard")


for product in BUILDABLE:
    target = board(product)
    for profile in target["profiles"]:
        assert profile_config(target, profile), (product, profile)


# Every SoC family runs its own kernel comparison, and only that one.
source = (ROOT / ".internal/build-engine/compile/recipient.sh").read_text(encoding="utf-8")
assert "tools/prepare-usb-media-kernel.py" not in source
assert source.index("# Classic USB media policy") < source.index('make -C "$trunk" config')
start = source.index('\nif [ "$soc" = MT7620 ]; then\n  python3 tools/mt7620/kernel.py')
block = source[start:source.index('\nif [ "${RECIPIENT_PREPARE_ONLY', start)]
for soc, checker in {"MT7620": "tools/mt7620/kernel.py", "RT3883": "tools/rt3883/kernel.py",
                     "MT7628": "tools/mt7628/kernel.py",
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

print(f"PASS: bound image checks for all {len(BUILDABLE)} recipient boards")
