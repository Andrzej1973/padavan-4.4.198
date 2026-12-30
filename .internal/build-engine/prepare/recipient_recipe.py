#!/usr/bin/env python3
"""Replay the WR1200JS workflow steps for another board.

build-padavan-4.4-wr1200js.yml is the only recipe. Every preparation step
between the source checkout and the compiler runs here unchanged, so a service
update of WR1200JS reaches the recipient boards without a second copy. A step
that is new, renamed or conditional stops the build until it is classified.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools/recipient"))
import registry
from registry import ROOT, board

sys.path.insert(0, str(ROOT / ".internal/build-engine/configuration"))
from manual_config import resolve_config

WORKFLOW = ROOT / ".github/workflows/build-padavan-4.4-wr1200js.yml"
FIRST = "Fetch pinned Padavan 4.4.198 source"
COMPILE = "Build WR1200JS firmware"
COMPILER_ANCHOR = 'if [[ "${{ inputs.evidence_only }}" == true ]]; then\n'
# The caller restores this cache itself.
SKIPPED = {"Restore verified source dependency cache"}
# Only for boards with "linux": "4.4.302" in .internal/firmware/boards/boards.json.
KERNEL_UPDATE = "Update the kernel to Linux 4.4.302"
VERIFY = (
    "Verify the tcpdump executable and SSP runtime in ROMFS",
    "Verify compiled WR1200JS firmware",
    "Verify staged firmware upload tmpfs action",
    "Verify station capacities from compiled radio flags",
    "Record effective WAN switch topology",
    "Verify every served WebUI file has an httpd route",
    "Verify complete EoIP WebUI and controller in ROMFS",
)
VALUES = {"steps.source.outputs.sha": "GITHUB_SHA", "inputs.toolchain_variant": "ssp"}


def load_steps(text):
    """Return the steps of the workflow job without a YAML dependency."""
    steps = []
    lines = text.splitlines()
    index = lines.index("    steps:") + 1
    while index < len(lines):
        line = lines[index]
        if line and not line.startswith("      "):
            break
        if line.startswith("      - "):
            steps.append({"env": {}})
            line = "        " + line[8:]
        match = re.match(r"        ([a-z-]+):(?: (.*))?$", line)
        index += 1
        if not match:
            continue
        key, value = match[1], (match[2] or "").strip()
        if key == "run" and value in ("|", ""):
            body = []
            while index < len(lines) and (not lines[index] or lines[index].startswith("          ")):
                body.append(lines[index][10:])
                index += 1
            steps[-1]["run"] = "\n".join(body).rstrip("\n") + "\n"
        elif key == "env":
            while index < len(lines) and lines[index].startswith("          "):
                name, item = lines[index].strip().split(": ", 1)
                steps[-1]["env"][name] = item.strip("'\"")
                index += 1
        else:
            steps[-1][key] = value.strip("'\"") if key != "run" else value + "\n"
    return steps


def named(steps, name):
    found = [step for step in steps if step.get("name") == name]
    if len(found) != 1:
        raise SystemExit(f"WR1200JS recipe step is missing or duplicated: {name}")
    return found[0]


def preparation(steps, linux):
    names = [step.get("name") for step in steps]
    selected = []
    for step in steps[names.index(FIRST):names.index(COMPILE)]:
        name = step.get("name")
        if name in SKIPPED or (name == KERNEL_UPDATE and linux != "4.4.302"):
            continue
        if name == KERNEL_UPDATE:
            step = {key: value for key, value in step.items() if key != "if"}
        if "run" not in step or "if" in step:
            raise SystemExit(f"Classify the new WR1200JS recipe step for recipient boards: {name}")
        selected.append(step)
    compile_step = dict(named(steps, COMPILE))
    if compile_step["run"].count(COMPILER_ANCHOR) != 1:
        raise SystemExit("The WR1200JS compiler invocation changed")
    compile_step["run"] = compile_step["run"].split(COMPILER_ANCHOR)[0]
    compile_step["name"] = "Last WR1200JS source preparation"
    return selected + [compile_step]


def expand(text):
    def value(match):
        key = match[1].strip()
        if key not in VALUES:
            raise SystemExit("Unsupported workflow expression: " + key)
        return os.environ[VALUES[key]] if VALUES[key].isupper() else VALUES[key]
    return re.sub(r"\$\{\{(.*?)\}\}", value, text)


def replace(script, old, new, count=1):
    if script.count(old) != count:
        raise SystemExit(f"Expected {count} of {old!r} in the WR1200JS image checks, found {script.count(old)}")
    return script.replace(old, new)


def drop(script, *needles):
    kept = []
    for line in script.splitlines(keepends=True):
        if any(needle in line for needle in needles):
            continue
        kept.append(line)
    for needle in needles:
        if needle not in script:
            raise SystemExit("WR1200JS image check changed: " + needle)
    return "".join(kept)


def bind_checks(step, target):
    """Point the WR1200JS image checks at the recipient's identity and limits."""
    script, name, product = step["run"], step["name"], target["product"]
    if name == "Verify compiled WR1200JS firmware":
        script = replace(script, "--board WR1200JS", f"--board {product}")
        script = replace(script, "prepare-firmware-recovery-note.py . --verify-image",
                         f"prepare-firmware-recovery-note.py . --verify-image --board {product}")
        script = replace(script, "'YouHua WR1200JS'", f"'{target['model']}'")
        script = replace(script, "$((0xf70000))", f"$(({target['firmware_limit']}))")
        script = replace(script, "WR1200JS 0xF70000 partition", f"{product} firmware partition")
        script = replace(script, "verify-wifi-5g-wnm-image.py .", f"verify-wifi-5g-wnm-image.py . --model {product}")
        script = replace(script, "verify-cake-image.py .", f"verify-cake-image.py . --model {product}")
        script = replace(script, "python3 ../tools/wifi-capabilities/apply-board-capabilities.py . \\\n"
                         "  --manifest ../tools/wifi-capabilities/boards/wr1200js.json \\\n"
                         "  --verify-image --report ../wifi-capability-report.json\n", "")
        if target["radio_5g"] == "MT7610E" and target["soc"] == "MT7621":
            # The MT7610E driver has no RSSI thresholds, so it has no RSSI observer either.
            script = replace(script, "for radio in mt76x2 mt76x3; do", "for radio in mt76x3; do")
        if target["soc"] == "MT7620":
            # 2.4 GHz is rt2860v2 in vmlinux; tools/mt7620/image.sh checks it.
            script = replace(script, "for radio in mt76x2 mt76x3; do", "for radio in mt76x2; do")
            # No USB 3.0 host and no hardware NAT either.
            script = drop(script, "verify-wifi-kvr-image.py", "'CONFIG_MT7603E_BAND_STEERING_7603=y'",
                          "'Enabled module, requested offload [WAN]<->[LAN]'",
                          "'^CONFIG_USB_XHCI_MTK=m$'", "-name xhci-hcd.ko", "-name xhci-mtk.ko")
        if target["soc"] == "RT3883":
            # The radios are rt2860v2 in vmlinux and rt3090_ap.ko; tools/rt3883/image.sh checks them.
            script = replace(script, "for radio in mt76x2 mt76x3; do", "for radio in; do")
            script = drop(script, "verify-wifi-kvr-image.py", "verify-wifi-5g-wnm-image.py",
                          "'CONFIG_MT7603E_BAND_STEERING_7603=y'",
                          "'Enabled module, requested offload [WAN]<->[LAN]'",
                          "'^CONFIG_USB_XHCI_MTK=m$'", "-name xhci-hcd.ko", "-name xhci-mtk.ko")
        if target["soc"] == "MT7628":
            # tools/mt7628/image.sh checks mt7628_ap.ko; MT7610E has only the 802.11v check.
            script = replace(script, "for radio in mt76x2 mt76x3; do", "for radio in; do")
            script = drop(script, "verify-wifi-kvr-image.py")
            if "WR_BAND_STEERING" not in target["excluded"]:
                # Neither an MT7603E radio nor hardware NAT.
                script = drop(script, "'CONFIG_MT7603E_BAND_STEERING_7603=y'",
                              "'Enabled module, requested offload [WAN]<->[LAN]'")
            if target["radio_5g"] == "none":
                script = drop(script, "verify-wifi-5g-wnm-image.py")
        if target["radio_5g"] == "none":
            for checker in ("shared-wifi/verify-ui-image.py", "verify-wifi-qr-image.py"):
                script = replace(script, checker + " trunk/romfs", checker + " trunk/romfs --single-radio")
        if "SSLOCAL" in target["excluded"]:
            script = drop(script, "verify-shadowsocks-status-image.py", "prepare-shadowsocks-localization.py")
        if "WIREGUARD" in target["excluded"]:
            # No VPN client or server pages.
            script = drop(script, "vpn-status/verify-image.py")
        if "DDNS_SSL" in target["excluded"]:
            script = replace(script, "python3 ../.internal/firmware/overlay/padavan-4.4/scripts/verify-ddns-elf.py \\
"
                             "  trunk/romfs ../ddns-elf-dependencies.json\n", "")
        if "CURL" in target["excluded"]:
            # The list update page downloads its lists with curl.
            script = replace(script, "if ci_grep '^CONFIG_FIRMWARE_INCLUDE_IPSET=y$' trunk/.config; then\n",
                             "test -x trunk/romfs/sbin/ipset\nif false; then\n")
        if not target["usb_ports"]:
            script = drop(script, "'^CONFIG_FIRMWARE_ENABLE_USB=y            # The SDK installs filesystem tools only on boards with storage.
            script = replace(script, "if ci_grep '^CONFIG_FIRMWARE_INCLUDE_FS_TOOLS=y$' trunk/.config; then\n",
                             "for utility in e2fsck mke2fs dosfsck; do\n"
                             "  test ! -e \"trunk/romfs/sbin/$utility\"\n"
                             "done\n"
                             "if false; then\n")
    elif name == "Verify station capacities from compiled radio flags" and target["soc"] == "MT7628":
        second = {"MT7610E": "mt7610", "none": "none"}[target["radio_5g"]]
        script = replace(script, "check-built-radio-capacity.py padavan-4.4",
                         f"check-built-radio-capacity.py padavan-4.4 --first-radio mt7628 --second-radio {second}")
    elif name == "Verify station capacities from compiled radio flags" and target["radio_5g"] == "MT7610E":
        script = replace(script, "check-built-radio-capacity.py padavan-4.4",
                         "check-built-radio-capacity.py padavan-4.4 --second-radio mt7610")
    elif name == "Verify station capacities from compiled radio flags" and target["soc"] == "MT7620":
        script = replace(script, "check-built-radio-capacity.py padavan-4.4",
                         "check-built-radio-capacity.py padavan-4.4 --first-radio mi-mini")
    elif name == "Verify station capacities from compiled radio flags" and target["soc"] == "RT3883":
        script = replace(script, "check-built-radio-capacity.py padavan-4.4",
                         "check-built-radio-capacity.py padavan-4.4 --first-radio rt3883/rt2860v2 "
                         "--second-radio rt3883/rt3090")
    elif name == "Verify every served WebUI file has an httpd route":
        script = replace(script, "BOARD_WR1200JS", target["macro"])
    if "WR1200JS" in script:
        raise SystemExit(f"Unbound WR1200JS value in the image check: {name}")
    return {**step, "run": script}


def execute(steps, environment, keep_going=False):
    """Run the steps; image checks go on after a failure so that one build shows them all."""
    failed = []
    for number, step in enumerate(steps, 1):
        print(f"::group::[{number}/{len(steps)}] {step['name']}", flush=True)
        with tempfile.TemporaryDirectory() as folder:
            script, variables = Path(folder, "step.sh"), Path(folder, "env")
            script.write_text(expand(step["run"]), encoding="utf-8", newline="\n")
            variables.touch()
            env = {**environment, **{key: expand(value) for key, value in step["env"].items()},
                   "GITHUB_ENV": str(variables), "GITHUB_OUTPUT": str(Path(folder, "output"))}
            result = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", str(script)],
                                    cwd=ROOT, env=env)
            exported = variables.read_text(encoding="utf-8")
        print("::endgroup::", flush=True)
        if result.returncode:
            print(f"::error::WR1200JS recipe step failed: {step['name']}", flush=True)
            if not keep_going:
                raise SystemExit(result.returncode)
            failed.append(step["name"])
        for line in exported.splitlines():
            name, value = line.split("=", 1)
            environment[name] = value
        if exported and os.environ.get("GITHUB_ENV"):
            with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as stream:
                stream.write(exported)
    if failed:
        raise SystemExit("Failed WR1200JS image checks: " + "; ".join(failed))


def resolve_profile_config(target, profile, config_overrides=None):
    """Return target-identity and donor-identity config copies plus validation evidence."""
    config = registry.profile_config(target, profile)
    try:
        requested, report = resolve_config(ROOT, target, profile, config, config_overrides)
    except ValueError as error:
        raise SystemExit(str(error)) from error

    identity = f'CONFIG_FIRMWARE_PRODUCT_ID="{target["product"]}"'
    donor_identity = 'CONFIG_FIRMWARE_PRODUCT_ID="WR1200JS"'
    if requested.count(identity + "\n") != 1:
        raise SystemExit(f"{config}: exactly one product ID matching {target['product']} is required")
    donor = requested.replace(identity + "\n", donor_identity + "\n", 1)
    if "WR_BAND_STEERING" in target["excluded"]:
        source = "CONFIG_FIRMWARE_INCLUDE_WR_BAND_STEERING=n\n"
        if donor.count(source) != 1:
            raise SystemExit(f"{config}: expected one disabled donor Band Steering selector")
        donor = donor.replace(source, "CONFIG_FIRMWARE_INCLUDE_WR_BAND_STEERING=y\n", 1)
    return requested, donor, report


def profile_config(target, profile, config_overrides=None):
    """Compatibility wrapper used by recipe regression tests."""
    return resolve_profile_config(target, profile, config_overrides)[1]


def request_config(target, profile, config_overrides=None):
    """Resolve the selected request without changing its tracked board config."""
    requested, donor, report = resolve_profile_config(target, profile, config_overrides)
    source_sha = os.environ.get("GITHUB_SHA")
    if not source_sha:
        source_sha = subprocess.check_output(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True
        ).strip()
    if not re.fullmatch(r"[0-9a-f]{40}", source_sha):
        raise SystemExit("Recipient config source revision must be the full 40-character Git SHA")
    report["source_sha"] = source_sha
    (ROOT / "firmware-requested.config").write_text(requested, encoding="utf-8", newline="\n")
    (ROOT / "firmware-config-validation.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    (ROOT / ".internal/firmware/boards/profiles/wr1200js.config").write_text(
        donor, encoding="utf-8", newline="\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("list", "prepare", "verify"))
    parser.add_argument("--board", required=True)
    parser.add_argument("--profile", choices=("Standard", "SQM", "IoT", "Performance"), default="Standard")
    parser.add_argument("--config-overrides", default="", help="Optional custom config under .internal/firmware/boards/custom/")
    args = parser.parse_args()
    recipe = load_steps(WORKFLOW.read_text(encoding="utf-8"))
    selected_board = board(args.board)
    if args.phase == "verify":
        # The switch topology record reads the MT7621 Ethernet driver.
        skipped = {"Record effective WAN switch topology"} if selected_board["soc"] in ("MT7620", "MT7628", "RT3883") else set()
        if "TCPDUMP" in selected_board["excluded"]:
            skipped.add("Verify the tcpdump executable and SSP runtime in ROMFS")
        plan = [bind_checks(named(recipe, name), selected_board) for name in VERIFY if name not in skipped]
    else:
        plan = preparation(recipe, selected_board["linux"])
    if args.phase == "list":
        print("\n".join(step["name"] for step in plan))
    else:
        if os.environ.get("GITHUB_ACTIONS") != "true":
            raise SystemExit("The recipe rewrites its checkout; run it in GitHub Actions")
        if args.phase == "prepare":
            request_config(selected_board, args.profile, args.config_overrides or None)
        execute(plan, dict(os.environ), keep_going=args.phase == "verify")


if __name__ == "__main__":
    main()
", "'^CONFIG_USB_STORAGE=m            # The SDK installs filesystem tools only on boards with storage.
            script = replace(script, "if ci_grep '^CONFIG_FIRMWARE_INCLUDE_FS_TOOLS=y$' trunk/.config; then\n",
                             "for utility in e2fsck mke2fs dosfsck; do\n"
                             "  test ! -e \"trunk/romfs/sbin/$utility\"\n"
                             "done\n"
                             "if false; then\n")
    elif name == "Verify station capacities from compiled radio flags" and target["soc"] == "MT7628":
        second = {"MT7610E": "mt7610", "none": "none"}[target["radio_5g"]]
        script = replace(script, "check-built-radio-capacity.py padavan-4.4",
                         f"check-built-radio-capacity.py padavan-4.4 --first-radio mt7628 --second-radio {second}")
    elif name == "Verify station capacities from compiled radio flags" and target["radio_5g"] == "MT7610E":
        script = replace(script, "check-built-radio-capacity.py padavan-4.4",
                         "check-built-radio-capacity.py padavan-4.4 --second-radio mt7610")
    elif name == "Verify station capacities from compiled radio flags" and target["soc"] == "MT7620":
        script = replace(script, "check-built-radio-capacity.py padavan-4.4",
                         "check-built-radio-capacity.py padavan-4.4 --first-radio mi-mini")
    elif name == "Verify station capacities from compiled radio flags" and target["soc"] == "RT3883":
        script = replace(script, "check-built-radio-capacity.py padavan-4.4",
                         "check-built-radio-capacity.py padavan-4.4 --first-radio rt3883/rt2860v2 "
                         "--second-radio rt3883/rt3090")
    elif name == "Verify every served WebUI file has an httpd route":
        script = replace(script, "BOARD_WR1200JS", target["macro"])
    if "WR1200JS" in script:
        raise SystemExit(f"Unbound WR1200JS value in the image check: {name}")
    return {**step, "run": script}


def execute(steps, environment, keep_going=False):
    """Run the steps; image checks go on after a failure so that one build shows them all."""
    failed = []
    for number, step in enumerate(steps, 1):
        print(f"::group::[{number}/{len(steps)}] {step['name']}", flush=True)
        with tempfile.TemporaryDirectory() as folder:
            script, variables = Path(folder, "step.sh"), Path(folder, "env")
            script.write_text(expand(step["run"]), encoding="utf-8", newline="\n")
            variables.touch()
            env = {**environment, **{key: expand(value) for key, value in step["env"].items()},
                   "GITHUB_ENV": str(variables), "GITHUB_OUTPUT": str(Path(folder, "output"))}
            result = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", str(script)],
                                    cwd=ROOT, env=env)
            exported = variables.read_text(encoding="utf-8")
        print("::endgroup::", flush=True)
        if result.returncode:
            print(f"::error::WR1200JS recipe step failed: {step['name']}", flush=True)
            if not keep_going:
                raise SystemExit(result.returncode)
            failed.append(step["name"])
        for line in exported.splitlines():
            name, value = line.split("=", 1)
            environment[name] = value
        if exported and os.environ.get("GITHUB_ENV"):
            with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as stream:
                stream.write(exported)
    if failed:
        raise SystemExit("Failed WR1200JS image checks: " + "; ".join(failed))


def profile_config(target, profile):
    """Resolve the recipient's selected services and the profile-owned SQM value."""
    if profile not in target["profiles"]:
        raise SystemExit(f"{target['product']} does not support {profile}")
    config = registry.profile_config(target, profile)
    lines = config.read_text(encoding="utf-8").splitlines(keepends=True)
    toggles = set()
    for line in lines:
        active = re.fullmatch(r"(CONFIG_FIRMWARE_(?:INCLUDE|ENABLE)_\w+)=(.*)", line.rstrip())
        disabled = re.fullmatch(r"# (CONFIG_FIRMWARE_(?:INCLUDE|ENABLE)_\w+) is not set", line.rstrip())
        if active and active[2] not in ("y", "n"):
            raise SystemExit(f"{config.name}: {active[1]} requires y or n")
        setting = active or disabled
        if setting:
            key = setting[1]
            if key in toggles:
                raise SystemExit(f"{config.name}: duplicate {key}")
            toggles.add(key)

    identity = f'CONFIG_FIRMWARE_PRODUCT_ID="{target["product"]}"'
    identities = [index for index, line in enumerate(lines) if line.startswith("CONFIG_FIRMWARE_PRODUCT_ID=")]
    if len(identities) != 1 or lines[identities[0]].rstrip("\n") != identity:
        raise SystemExit(f"{config.name} needs exactly one product ID matching {target['product']}")

    usb = "y" if target["usb_ports"] else "n"
    usb_settings = [line.rstrip("\n") for line in lines if line.startswith("CONFIG_FIRMWARE_ENABLE_USB=")]
    if usb_settings != [f"CONFIG_FIRMWARE_ENABLE_USB={usb}"]:
        raise SystemExit(f"{config.name}: {target['product']} requires CONFIG_FIRMWARE_ENABLE_USB={usb}")

    settings = [index for index, line in enumerate(lines) if
                line.startswith("CONFIG_FIRMWARE_INCLUDE_SQM=") or
                line.rstrip("\n") == "# CONFIG_FIRMWARE_INCLUDE_SQM is not set"]
    if len(settings) != 1 or lines[settings[0]].rstrip("\n") not in (
        "CONFIG_FIRMWARE_INCLUDE_SQM=y",
        "CONFIG_FIRMWARE_INCLUDE_SQM=n",
        "# CONFIG_FIRMWARE_INCLUDE_SQM is not set",
    ):
        raise SystemExit(f"{config.name} needs exactly one valid CONFIG_FIRMWARE_INCLUDE_SQM selector")
    lines[settings[0]] = f"CONFIG_FIRMWARE_INCLUDE_SQM={'y' if profile == 'SQM' else 'n'}\n"
    lines[identities[0]] = 'CONFIG_FIRMWARE_PRODUCT_ID="WR1200JS"\n'
    text = "".join(lines)
    if "WR_BAND_STEERING" in target["excluded"]:
        # The preparation patches the shared sources for steering; bind.py deselects it for this board.
        text = replace(text, "CONFIG_FIRMWARE_INCLUDE_WR_BAND_STEERING=n\n", "CONFIG_FIRMWARE_INCLUDE_WR_BAND_STEERING=y\n")
    return text


def request_config(target, profile):
    """Put the resolved config where the WR1200JS preparation steps read it."""
    (ROOT / ".internal/firmware/boards/profiles/wr1200js.config").write_text(
        profile_config(target, profile), encoding="utf-8", newline="\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("list", "prepare", "verify"))
    parser.add_argument("--board", required=True)
    parser.add_argument("--profile", choices=("Standard", "SQM", "IoT", "Performance"), default="Standard")
    args = parser.parse_args()
    recipe = load_steps(WORKFLOW.read_text(encoding="utf-8"))
    selected_board = board(args.board)
    if args.phase == "verify":
        # The switch topology record reads the MT7621 Ethernet driver.
        skipped = {"Record effective WAN switch topology"} if selected_board["soc"] in ("MT7620", "MT7628", "RT3883") else set()
        if "TCPDUMP" in selected_board["excluded"]:
            skipped.add("Verify the tcpdump executable and SSP runtime in ROMFS")
        plan = [bind_checks(named(recipe, name), selected_board) for name in VERIFY if name not in skipped]
    else:
        plan = preparation(recipe, selected_board["linux"])
    if args.phase == "list":
        print("\n".join(step["name"] for step in plan))
    else:
        if os.environ.get("GITHUB_ACTIONS") != "true":
            raise SystemExit("The recipe rewrites its checkout; run it in GitHub Actions")
        if args.phase == "prepare":
            request_config(selected_board, args.profile)
        execute(plan, dict(os.environ), keep_going=args.phase == "verify")


if __name__ == "__main__":
    main()
",
                          "'^CONFIG_USB_XHCI_MTK=m            # The SDK installs filesystem tools only on boards with storage.
            script = replace(script, "if ci_grep '^CONFIG_FIRMWARE_INCLUDE_FS_TOOLS=y$' trunk/.config; then\n",
                             "for utility in e2fsck mke2fs dosfsck; do\n"
                             "  test ! -e \"trunk/romfs/sbin/$utility\"\n"
                             "done\n"
                             "if false; then\n")
    elif name == "Verify station capacities from compiled radio flags" and target["soc"] == "MT7628":
        second = {"MT7610E": "mt7610", "none": "none"}[target["radio_5g"]]
        script = replace(script, "check-built-radio-capacity.py padavan-4.4",
                         f"check-built-radio-capacity.py padavan-4.4 --first-radio mt7628 --second-radio {second}")
    elif name == "Verify station capacities from compiled radio flags" and target["radio_5g"] == "MT7610E":
        script = replace(script, "check-built-radio-capacity.py padavan-4.4",
                         "check-built-radio-capacity.py padavan-4.4 --second-radio mt7610")
    elif name == "Verify station capacities from compiled radio flags" and target["soc"] == "MT7620":
        script = replace(script, "check-built-radio-capacity.py padavan-4.4",
                         "check-built-radio-capacity.py padavan-4.4 --first-radio mi-mini")
    elif name == "Verify station capacities from compiled radio flags" and target["soc"] == "RT3883":
        script = replace(script, "check-built-radio-capacity.py padavan-4.4",
                         "check-built-radio-capacity.py padavan-4.4 --first-radio rt3883/rt2860v2 "
                         "--second-radio rt3883/rt3090")
    elif name == "Verify every served WebUI file has an httpd route":
        script = replace(script, "BOARD_WR1200JS", target["macro"])
    if "WR1200JS" in script:
        raise SystemExit(f"Unbound WR1200JS value in the image check: {name}")
    return {**step, "run": script}


def execute(steps, environment, keep_going=False):
    """Run the steps; image checks go on after a failure so that one build shows them all."""
    failed = []
    for number, step in enumerate(steps, 1):
        print(f"::group::[{number}/{len(steps)}] {step['name']}", flush=True)
        with tempfile.TemporaryDirectory() as folder:
            script, variables = Path(folder, "step.sh"), Path(folder, "env")
            script.write_text(expand(step["run"]), encoding="utf-8", newline="\n")
            variables.touch()
            env = {**environment, **{key: expand(value) for key, value in step["env"].items()},
                   "GITHUB_ENV": str(variables), "GITHUB_OUTPUT": str(Path(folder, "output"))}
            result = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", str(script)],
                                    cwd=ROOT, env=env)
            exported = variables.read_text(encoding="utf-8")
        print("::endgroup::", flush=True)
        if result.returncode:
            print(f"::error::WR1200JS recipe step failed: {step['name']}", flush=True)
            if not keep_going:
                raise SystemExit(result.returncode)
            failed.append(step["name"])
        for line in exported.splitlines():
            name, value = line.split("=", 1)
            environment[name] = value
        if exported and os.environ.get("GITHUB_ENV"):
            with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as stream:
                stream.write(exported)
    if failed:
        raise SystemExit("Failed WR1200JS image checks: " + "; ".join(failed))


def profile_config(target, profile):
    """Resolve the recipient's selected services and the profile-owned SQM value."""
    if profile not in target["profiles"]:
        raise SystemExit(f"{target['product']} does not support {profile}")
    config = registry.profile_config(target, profile)
    lines = config.read_text(encoding="utf-8").splitlines(keepends=True)
    toggles = set()
    for line in lines:
        active = re.fullmatch(r"(CONFIG_FIRMWARE_(?:INCLUDE|ENABLE)_\w+)=(.*)", line.rstrip())
        disabled = re.fullmatch(r"# (CONFIG_FIRMWARE_(?:INCLUDE|ENABLE)_\w+) is not set", line.rstrip())
        if active and active[2] not in ("y", "n"):
            raise SystemExit(f"{config.name}: {active[1]} requires y or n")
        setting = active or disabled
        if setting:
            key = setting[1]
            if key in toggles:
                raise SystemExit(f"{config.name}: duplicate {key}")
            toggles.add(key)

    identity = f'CONFIG_FIRMWARE_PRODUCT_ID="{target["product"]}"'
    identities = [index for index, line in enumerate(lines) if line.startswith("CONFIG_FIRMWARE_PRODUCT_ID=")]
    if len(identities) != 1 or lines[identities[0]].rstrip("\n") != identity:
        raise SystemExit(f"{config.name} needs exactly one product ID matching {target['product']}")

    usb = "y" if target["usb_ports"] else "n"
    usb_settings = [line.rstrip("\n") for line in lines if line.startswith("CONFIG_FIRMWARE_ENABLE_USB=")]
    if usb_settings != [f"CONFIG_FIRMWARE_ENABLE_USB={usb}"]:
        raise SystemExit(f"{config.name}: {target['product']} requires CONFIG_FIRMWARE_ENABLE_USB={usb}")

    settings = [index for index, line in enumerate(lines) if
                line.startswith("CONFIG_FIRMWARE_INCLUDE_SQM=") or
                line.rstrip("\n") == "# CONFIG_FIRMWARE_INCLUDE_SQM is not set"]
    if len(settings) != 1 or lines[settings[0]].rstrip("\n") not in (
        "CONFIG_FIRMWARE_INCLUDE_SQM=y",
        "CONFIG_FIRMWARE_INCLUDE_SQM=n",
        "# CONFIG_FIRMWARE_INCLUDE_SQM is not set",
    ):
        raise SystemExit(f"{config.name} needs exactly one valid CONFIG_FIRMWARE_INCLUDE_SQM selector")
    lines[settings[0]] = f"CONFIG_FIRMWARE_INCLUDE_SQM={'y' if profile == 'SQM' else 'n'}\n"
    lines[identities[0]] = 'CONFIG_FIRMWARE_PRODUCT_ID="WR1200JS"\n'
    text = "".join(lines)
    if "WR_BAND_STEERING" in target["excluded"]:
        # The preparation patches the shared sources for steering; bind.py deselects it for this board.
        text = replace(text, "CONFIG_FIRMWARE_INCLUDE_WR_BAND_STEERING=n\n", "CONFIG_FIRMWARE_INCLUDE_WR_BAND_STEERING=y\n")
    return text


def request_config(target, profile):
    """Put the resolved config where the WR1200JS preparation steps read it."""
    (ROOT / ".internal/firmware/boards/profiles/wr1200js.config").write_text(
        profile_config(target, profile), encoding="utf-8", newline="\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("list", "prepare", "verify"))
    parser.add_argument("--board", required=True)
    parser.add_argument("--profile", choices=("Standard", "SQM", "IoT", "Performance"), default="Standard")
    args = parser.parse_args()
    recipe = load_steps(WORKFLOW.read_text(encoding="utf-8"))
    selected_board = board(args.board)
    if args.phase == "verify":
        # The switch topology record reads the MT7621 Ethernet driver.
        skipped = {"Record effective WAN switch topology"} if selected_board["soc"] in ("MT7620", "MT7628", "RT3883") else set()
        if "TCPDUMP" in selected_board["excluded"]:
            skipped.add("Verify the tcpdump executable and SSP runtime in ROMFS")
        plan = [bind_checks(named(recipe, name), selected_board) for name in VERIFY if name not in skipped]
    else:
        plan = preparation(recipe, selected_board["linux"])
    if args.phase == "list":
        print("\n".join(step["name"] for step in plan))
    else:
        if os.environ.get("GITHUB_ACTIONS") != "true":
            raise SystemExit("The recipe rewrites its checkout; run it in GitHub Actions")
        if args.phase == "prepare":
            request_config(selected_board, args.profile)
        execute(plan, dict(os.environ), keep_going=args.phase == "verify")


if __name__ == "__main__":
    main()
", "-name xhci-hcd.ko", "-name xhci-mtk.ko")
            # The SDK installs filesystem tools only on boards with storage.
            script = replace(script, "if ci_grep '^CONFIG_FIRMWARE_INCLUDE_FS_TOOLS=y$' trunk/.config; then\n",
                             "for utility in e2fsck mke2fs dosfsck; do\n"
                             "  test ! -e \"trunk/romfs/sbin/$utility\"\n"
                             "done\n"
                             "if false; then\n")
    elif name == "Verify station capacities from compiled radio flags" and target["soc"] == "MT7628":
        second = {"MT7610E": "mt7610", "none": "none"}[target["radio_5g"]]
        script = replace(script, "check-built-radio-capacity.py padavan-4.4",
                         f"check-built-radio-capacity.py padavan-4.4 --first-radio mt7628 --second-radio {second}")
    elif name == "Verify station capacities from compiled radio flags" and target["radio_5g"] == "MT7610E":
        script = replace(script, "check-built-radio-capacity.py padavan-4.4",
                         "check-built-radio-capacity.py padavan-4.4 --second-radio mt7610")
    elif name == "Verify station capacities from compiled radio flags" and target["soc"] == "MT7620":
        script = replace(script, "check-built-radio-capacity.py padavan-4.4",
                         "check-built-radio-capacity.py padavan-4.4 --first-radio mi-mini")
    elif name == "Verify station capacities from compiled radio flags" and target["soc"] == "RT3883":
        script = replace(script, "check-built-radio-capacity.py padavan-4.4",
                         "check-built-radio-capacity.py padavan-4.4 --first-radio rt3883/rt2860v2 "
                         "--second-radio rt3883/rt3090")
    elif name == "Verify every served WebUI file has an httpd route":
        script = replace(script, "BOARD_WR1200JS", target["macro"])
    if "WR1200JS" in script:
        raise SystemExit(f"Unbound WR1200JS value in the image check: {name}")
    return {**step, "run": script}


def execute(steps, environment, keep_going=False):
    """Run the steps; image checks go on after a failure so that one build shows them all."""
    failed = []
    for number, step in enumerate(steps, 1):
        print(f"::group::[{number}/{len(steps)}] {step['name']}", flush=True)
        with tempfile.TemporaryDirectory() as folder:
            script, variables = Path(folder, "step.sh"), Path(folder, "env")
            script.write_text(expand(step["run"]), encoding="utf-8", newline="\n")
            variables.touch()
            env = {**environment, **{key: expand(value) for key, value in step["env"].items()},
                   "GITHUB_ENV": str(variables), "GITHUB_OUTPUT": str(Path(folder, "output"))}
            result = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", str(script)],
                                    cwd=ROOT, env=env)
            exported = variables.read_text(encoding="utf-8")
        print("::endgroup::", flush=True)
        if result.returncode:
            print(f"::error::WR1200JS recipe step failed: {step['name']}", flush=True)
            if not keep_going:
                raise SystemExit(result.returncode)
            failed.append(step["name"])
        for line in exported.splitlines():
            name, value = line.split("=", 1)
            environment[name] = value
        if exported and os.environ.get("GITHUB_ENV"):
            with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as stream:
                stream.write(exported)
    if failed:
        raise SystemExit("Failed WR1200JS image checks: " + "; ".join(failed))


def profile_config(target, profile):
    """Resolve the recipient's selected services and the profile-owned SQM value."""
    if profile not in target["profiles"]:
        raise SystemExit(f"{target['product']} does not support {profile}")
    config = registry.profile_config(target, profile)
    lines = config.read_text(encoding="utf-8").splitlines(keepends=True)
    toggles = set()
    for line in lines:
        active = re.fullmatch(r"(CONFIG_FIRMWARE_(?:INCLUDE|ENABLE)_\w+)=(.*)", line.rstrip())
        disabled = re.fullmatch(r"# (CONFIG_FIRMWARE_(?:INCLUDE|ENABLE)_\w+) is not set", line.rstrip())
        if active and active[2] not in ("y", "n"):
            raise SystemExit(f"{config.name}: {active[1]} requires y or n")
        setting = active or disabled
        if setting:
            key = setting[1]
            if key in toggles:
                raise SystemExit(f"{config.name}: duplicate {key}")
            toggles.add(key)

    identity = f'CONFIG_FIRMWARE_PRODUCT_ID="{target["product"]}"'
    identities = [index for index, line in enumerate(lines) if line.startswith("CONFIG_FIRMWARE_PRODUCT_ID=")]
    if len(identities) != 1 or lines[identities[0]].rstrip("\n") != identity:
        raise SystemExit(f"{config.name} needs exactly one product ID matching {target['product']}")

    usb = "y" if target["usb_ports"] else "n"
    usb_settings = [line.rstrip("\n") for line in lines if line.startswith("CONFIG_FIRMWARE_ENABLE_USB=")]
    if usb_settings != [f"CONFIG_FIRMWARE_ENABLE_USB={usb}"]:
        raise SystemExit(f"{config.name}: {target['product']} requires CONFIG_FIRMWARE_ENABLE_USB={usb}")

    settings = [index for index, line in enumerate(lines) if
                line.startswith("CONFIG_FIRMWARE_INCLUDE_SQM=") or
                line.rstrip("\n") == "# CONFIG_FIRMWARE_INCLUDE_SQM is not set"]
    if len(settings) != 1 or lines[settings[0]].rstrip("\n") not in (
        "CONFIG_FIRMWARE_INCLUDE_SQM=y",
        "CONFIG_FIRMWARE_INCLUDE_SQM=n",
        "# CONFIG_FIRMWARE_INCLUDE_SQM is not set",
    ):
        raise SystemExit(f"{config.name} needs exactly one valid CONFIG_FIRMWARE_INCLUDE_SQM selector")
    lines[settings[0]] = f"CONFIG_FIRMWARE_INCLUDE_SQM={'y' if profile == 'SQM' else 'n'}\n"
    lines[identities[0]] = 'CONFIG_FIRMWARE_PRODUCT_ID="WR1200JS"\n'
    text = "".join(lines)
    if "WR_BAND_STEERING" in target["excluded"]:
        # The preparation patches the shared sources for steering; bind.py deselects it for this board.
        text = replace(text, "CONFIG_FIRMWARE_INCLUDE_WR_BAND_STEERING=n\n", "CONFIG_FIRMWARE_INCLUDE_WR_BAND_STEERING=y\n")
    return text


def request_config(target, profile):
    """Put the resolved config where the WR1200JS preparation steps read it."""
    (ROOT / ".internal/firmware/boards/profiles/wr1200js.config").write_text(
        profile_config(target, profile), encoding="utf-8", newline="\n"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("list", "prepare", "verify"))
    parser.add_argument("--board", required=True)
    parser.add_argument("--profile", choices=("Standard", "SQM", "IoT", "Performance"), default="Standard")
    args = parser.parse_args()
    recipe = load_steps(WORKFLOW.read_text(encoding="utf-8"))
    selected_board = board(args.board)
    if args.phase == "verify":
        # The switch topology record reads the MT7621 Ethernet driver.
        skipped = {"Record effective WAN switch topology"} if selected_board["soc"] in ("MT7620", "MT7628", "RT3883") else set()
        if "TCPDUMP" in selected_board["excluded"]:
            skipped.add("Verify the tcpdump executable and SSP runtime in ROMFS")
        plan = [bind_checks(named(recipe, name), selected_board) for name in VERIFY if name not in skipped]
    else:
        plan = preparation(recipe, selected_board["linux"])
    if args.phase == "list":
        print("\n".join(step["name"] for step in plan))
    else:
        if os.environ.get("GITHUB_ACTIONS") != "true":
            raise SystemExit("The recipe rewrites its checkout; run it in GitHub Actions")
        if args.phase == "prepare":
            request_config(selected_board, args.profile)
        execute(plan, dict(os.environ), keep_going=args.phase == "verify")


if __name__ == "__main__":
    main()
