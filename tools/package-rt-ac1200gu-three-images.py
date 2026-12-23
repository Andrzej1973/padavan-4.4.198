#!/usr/bin/env python3
"""Bundle the three verified ASUS Classic profiles from one CI revision."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import time

PROFILES = ("Standard", "SQM", "IoT")
NOTICE = "NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE"
TOOLCHAIN_SHA256 = "96aef96e44acadb0e84a11acdbd164f4a5b2f3803310a70431642d31f2850b1f"
MODELS = {
    "MI-R3Gv2": ("Xiaomi Mi Router 3G v2", "MI-R3GV2-PORT.md", ("steering-status.json", "wan-web-image.json")),
    "RT-AC1200GU": ("ASUS RT-AC1200GU", "RT-AC1200GU-PORT.md",
                   ("usbip-settings.json", "steering-status.json", "wan-web-image.json")),
    "SNR-ME1": ("SNR-CPE-ME1", "SNR-ME1-PORT.md", ("steering-status.json", "wan-web-image.json", "usbip-settings.json", "usbip-elf.json")),
}


def verified_files(folder, profile, revision, model):
    image, = folder.glob(f"{model}_*.trx")
    names = (image.name, "firmware.effective.config", "kernel.effective.config")
    files = {name: (folder / name).read_bytes() for name in names}
    digests = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}
    for line in (folder / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        if digests.pop(name, None) != digest:
            raise ValueError(f"{profile}: invalid checksum for {name}")
    if digests:
        raise ValueError(f"{profile}: incomplete checksums")
    build = (folder / "build.txt").read_text().splitlines()
    if not {f"revision={revision}", f"profile={profile}", f"board={model}"}.issubset(build):
        raise ValueError(f"{profile}: mismatched CI provenance")
    receipt = (folder / "toolchain-sha256.txt").read_text(encoding="ascii").split()
    if len(receipt) != 2 or receipt[0] != TOOLCHAIN_SHA256 or receipt[1] != "mipsel-linux-uclibc-source-candidate.tar.xz":
        raise ValueError(f"{profile}: firmware was not built with the pinned SSP toolchain")
    audit = json.loads((folder / "image.json").read_text())
    digest = hashlib.sha256(files[image.name]).hexdigest()
    if (audit.get("model"), audit.get("image_sha256"), audit.get("image_bytes")) != (
        model, digest, len(files[image.name])
    ) or not all(audit.get(key) is True for key in (
        "uboot_header_crc_verified", "payload_crc_verified", "isolated_trx_contents_verified"
    )):
        raise ValueError(f"{profile}: image audit does not match the TRX")
    for report in ("image.json", "build.txt", "toolchain-sha256.txt", *MODELS[model][2]):
        files[report] = (folder / report).read_bytes()
    wan_audit = json.loads(files["wan-web-image.json"])
    if wan_audit.get("schema") != 1 or wan_audit.get("success") is not True:
        raise ValueError(f"{profile}: WAN WebUI image verification failed")
    if profile != "Standard":
        report = "cake-image.json" if profile == "SQM" else "iot-classic.json"
        files[report] = (folder / report).read_bytes()
        if model in ("SNR-ME1", "MI-R3Gv2"):
            report_data = json.loads(files[report])
            if report_data.get("board") != model:
                raise ValueError(f"{profile}: profile report belongs to another board")
            if profile == "SQM":
                checks = report_data.get("checks", {})
                if checks.get("factory_off") is not True or any(value is not True for value in checks.values()):
                    raise ValueError("SQM: image checks or factory-OFF check failed")
            elif any(report_data.get(key) is not True for key in
                     ("classic_configuration_staged", "activation_control", "classic_navigation_staged")):
                raise ValueError("IoT: Classic configuration, activation or navigation check failed")
    files[f"{model}-Classic-{profile}-{revision[:8]}.trx"] = files.pop(image.name)
    return files, digest


def package(root, output, revision, model='RT-AC1200GU'):
    title, document, _ = MODELS[model]
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("Expected the complete build source Git SHA")
    files = {}
    seen = set()
    for profile in PROFILES:
        verified, digest = verified_files(root / profile, profile, revision, model)
        if digest in seen:
            raise ValueError(f"{profile}: duplicate image")
        seen.add(digest)
        files.update((f"{profile}/{name}", value) for name, value in verified.items())
    files["README.md"] = (
        f"# {title} Classic\n\n**{NOTICE}**\n\nBuild revision: `{revision}`.\n\n"
        "Standard: main and guest Wi-Fi. SQM: CAKE, factory OFF. IoT: isolated 2.4 GHz ra2.\n\n"
        "Only software validation was performed. Stock loader acceptance and hardware operation remain unverified.\n"
    ).encode()
    guide = Path(__file__).resolve().parents[1] / "docs" / document
    instructions = guide.read_text(encoding="utf-8").split("## Using the Classic profiles", 1)[1]
    if NOTICE not in instructions:
        raise ValueError("Instructions must carry the hardware testing label")
    guide_title = "ASUS" if model == "RT-AC1200GU" else title
    files["Instructions.md"] = (f"# Using the {guide_title} Classic profiles" + instructions).encode()
    files["SHA256SUMS"] = "".join(
        f"{hashlib.sha256(value).hexdigest()}  {name}\n" for name, value in sorted(files.items())
    ).encode()
    packer = Path(__file__).with_name("package-wr1200js-release.py")
    epoch = int(subprocess.check_output(
        ["git", "-C", str(packer.parent.parent), "show", "-s", "--format=%ct", revision], text=True
    ))
    runpy.run_path(str(packer))["write_release_zip"](output, files, sorted(files), time.gmtime(epoch)[:6])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("staging", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("revision")
    parser.add_argument("--model", choices=MODELS, default="RT-AC1200GU")
    args = parser.parse_args()
    package(args.staging, args.output, args.revision, args.model)
