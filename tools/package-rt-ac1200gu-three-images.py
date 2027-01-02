#!/usr/bin/env python3
"""Bundle the verified Classic profiles of one recipient board from one CI revision."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import time
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent / "recipient"))
from registry import board

PROFILE_NOTES = {
    "Standard": ("main and guest Wi-Fi", "- Standard includes main and guest Wi-Fi."),
    "SQM": ("CAKE, factory OFF", "- SQM includes CAKE with the factory state OFF."),
    "IoT": ("isolated 2.4 GHz ra2 with Ukrainian and English guides",
            "- IoT includes the isolated 2.4 GHz ra2 network and English and Ukrainian ra2 guides."),
    "Performance": ("compiled for speed", "- Performance has the services of Standard, compiled for speed (-O2)."),
}
COUNTS = {2: "two", 3: "three"}
# Boards whose Standard profile is compiled for size.
SIZE_NOTES = ("compiled for size", "- Standard is compiled for size (-Os). Take it if you need more free space.")
RECOVERY = "tp_recovery.bin"
SMALL_FLASH_CHANGES = (
    "Linux 4.4.302, the last 4.4 release of kernel.org.",
    "Shared software of WR1200JS that fits this flash: Inadyn 2.13.0, Dropbear 2026.95, MiniUPnPd 2.3.14 and PCRE2 10.50.",
    "The build checks that every kernel module matches the kernel. No image of this board has been started on a router.",
)
# Revision of a published ZIP whose tag names an older one.
PUBLISHED_REVISIONS = {}
SHARED_CHANGES = (
    "Shared software updates include OpenSSL 3.5.10, curl 8.24.0 with QUIC, nghttp2 1.72.0, nghttp3 1.20.0, ngtcp2 1.27.1, PCRE2 10.50, Inadyn 2.13.0, Dropbear 2026.95, tcpdump 4.99.7 and c-ares 1.34.9.",
    "MiniUPnPd (UPnP, NAT-PMP and PCP port mapping) is updated from 2.3.6 to 2.3.14 and compiled with stack protection. Port mapping has not been tried on a router.",
)
# Boards whose previous release already has the shared updates.
BOARD_CHANGES = {
    "MI-MINI": (
        *runpy.run_path(str(Path(__file__).with_name("release-changes.py")))["changes"]("101"),
        "The kernel is still Linux 4.4.302. MiniUPnPd 2.3.14: port mapping has not been tried on a router.",
    ),
    "RT-N56U": SMALL_FLASH_CHANGES,
    "TL_C20-V4": (
        "Linux 4.4.302, the last 4.4 release of kernel.org.",
        "Shared software of WR1200JS that fits this flash: OpenSSL 3.5.10, curl 8.24.0 with QUIC, Inadyn 2.13.0, Dropbear 2026.95 and MiniUPnPd 2.3.14.",
        SMALL_FLASH_CHANGES[2],
    ),
}
NOTICE = "NOT TESTED ON HARDWARE — NOT VERIFIED ON A PHYSICAL DEVICE"
TOOLCHAIN_SHA256 = "96aef96e44acadb0e84a11acdbd164f4a5b2f3803310a70431642d31f2850b1f"
CONFIG_EVIDENCE_REPORTS = (
    "firmware-requested.config",
    "firmware-config-validation.json",
    "firmware-config-checks.json",
    "target-busybox-audit.json",
)
RECIPIENT_REPORTS = (*CONFIG_EVIDENCE_REPORTS, "steering-status.json", "wan-web-image.json",
                     "shared-service-versions.json", "wifi-5g-wnm-image.json",
                     "kernel-parity.json", "recipient-binding.json")
USB_RECIPIENT_REPORTS = (*RECIPIENT_REPORTS, "usbip-settings.json")
MODELS = {
    "MI-R3Gv2": ("Xiaomi Mi Router 3G v2", "MI-R3GV2-PORT.md", RECIPIENT_REPORTS, "xiaomi-mi-r3gv2-classic-build", "build #1"),
    "RT-AC1200GU": ("ASUS RT-AC1200GU", "RT-AC1200GU-PORT.md", USB_RECIPIENT_REPORTS, "rt-ac1200gu-classic-build", "build #102"),
    "RT-N56UB1": ("ASUS RT-N56U B1", "RT-N56UB1-PORT.md", USB_RECIPIENT_REPORTS, "rt-n56ub1-classic-build", None),
    "SNR-ME1": ("SNR-CPE-ME1", "SNR-ME1-PORT.md", USB_RECIPIENT_REPORTS, "snr-me1-classic-build", "build #102"),
    "MI-4": ("Xiaomi Mi Router 4 (R4)", "MI-4-PORT-STATUS.md", RECIPIENT_REPORTS, "xiaomi-r4-classic-build", "build #102"),
    "MI-R3G": ("Xiaomi Mi Router 3G", "MI-R3G-PORT.md", USB_RECIPIENT_REPORTS, "mi-r3g-classic-build", None),
    "NEWIFI": ("Lenovo Newifi D1", "NEWIFI-D1-PORT.md", USB_RECIPIENT_REPORTS, "newifi-classic-build", None),
    "NEWIFI3": ("Newifi D2", "NEWIFI-D2-PORT.md", USB_RECIPIENT_REPORTS, "newifi3-classic-build", None),
    "A3004NS": ("TOTOLINK A3004NS", "A3004NS-PORT.md", USB_RECIPIENT_REPORTS, "a3004ns-classic-build", None),
    "MI-MINI": ("Xiaomi Mi WiFi Mini (R1CM)", "MI-MINI-PORT.md", (*USB_RECIPIENT_REPORTS, "band-steering-image.json"),
                "mi-mini-r1cm-build", "build #101"),
    "NEWIFI-MINI": ("Lenovo Newifi Mini", "NEWIFI-MINI-PORT.md", (*USB_RECIPIENT_REPORTS, "band-steering-image.json"),
                    "newifi-mini-classic-build", None),
    "MI3-SPI": ("Xiaomi Mi Router 3 with SPI flash", "MI-3-SPI-PORT.md",
                (*USB_RECIPIENT_REPORTS, "band-steering-image.json"), "mi-3-spi-classic-build", None),
    "MI-3": ("Xiaomi Mi Router 3", "MI-3-PORT.md", (*USB_RECIPIENT_REPORTS, "band-steering-image.json"),
             "mi-3-classic-build", None),
    # One radio: there are no Band Steering and 5 GHz reports.
    "MI-4C": ("Xiaomi Mi Router 4C", "MI-4C-PORT.md",
              (*CONFIG_EVIDENCE_REPORTS, "wan-web-image.json", "shared-service-versions.json", "kernel-parity.json", "recipient-binding.json"),
              "mi-4c-classic-build", None),
    # One 2.4 GHz radio: no Band Steering and no 802.11v of a 5 GHz driver.
    "RT-N14U": ("ASUS RT-N14U", "RT-N14U-PORT.md",
                tuple(name for name in USB_RECIPIENT_REPORTS
                      if name not in ("steering-status.json", "wifi-5g-wnm-image.json")),
                "rt-n14u-classic-build", None),
    # One MT7615D for both bands: there is no Band Steering service.
    "K2P": ("Phicomm K2P (A1/A2)", "K2P-PORT.md",
            (*CONFIG_EVIDENCE_REPORTS, "wan-web-image.json", "shared-service-versions.json", "wifi-5g-wnm-image.json",
             "wifi-kvr-image.json", "kernel-parity.json", "recipient-binding.json"),
            "k2p-classic-build", None),
    "TL_C20-V4": ("TP-Link Archer C20 v4", "ARCHER-C20-V4-PORT.md",
                  (*RECIPIENT_REPORTS, "tplink-image.json"), "archer-c20-v4-classic-build", None),
    "RT-N56U": ("ASUS RT-N56U A1", "RT-N56U-A1-PORT.md",
                (*CONFIG_EVIDENCE_REPORTS, "steering-status.json", "wan-web-image.json", "shared-service-versions.json",
                 "kernel-parity.json", "recipient-binding.json", "band-steering-image.json"),
                "rt-n56u-a1-classic-build", None),
}
MT7620_NOTES = (
    "Repeater: the router takes its Internet from 2.4 GHz or 5 GHz Wi-Fi, chosen by hand or automatically; every socket then serves the LAN.",
    "USB printers work through RAW (port 9100), LPR and USB/IP, and the printer page lists the network printers on the LAN.",
    "No IoT profile. The MT7620A radio has no 802.11k/v/r, and the switch driver has no IPTV port, tagged WAN, hardware NAT or hardware IGMP snooping; the pages do not offer them.",
)
BOARD_RELEASE_NOTES = {
    "RT-N56UB1": (
        "Initial Linux 4.4.302 port for ASUS RT-N56U B1 with the MT7603E and MT7612E radio pair and two USB 2.0 ports.",
        "Standard, SQM and isolated IoT use the shared WR1200JS Classic service recipe.",
    ),
    "RT-N56U": (
        "First build. Only for hardware revision A1 with the RT3883 processor, not for B1. 8 MiB parallel flash with firmware at 0x50000 and a limit of 0x790000 bytes, RTL8367M switch with one WAN and four LAN sockets, two USB 2.0 ports, RT3883 5 GHz and RT3092 2.4 GHz radios.",
        "Included: Privoxy, USB modems, WireGuard, AmneziaWG, USB drives with FAT, exFAT and ext4, and RAW printing (port 9100). There are no file sharing services.",
        "Left out because of the 8 MiB flash or the owner's choice: OpenSSL with everything that needs it (HTTPS WebUI, Stubby, DoH, curl, DDNS over HTTPS, IPSet list updates), Shadowsocks, ZeroTier, Zapret2, CAKE/SQM, NTFS, disk check and format tools, tcpdump, socat, iperf3, vlmcsd, USB/IP and LPR.",
        "No IoT profile: it needs an MT7603E radio. The radio drivers have no 802.11k/v/r and no signal thresholds, and there is no hardware NAT; the pages do not offer them.",
    ),
    "MI-4C": (
        "First build, for testing. 16 MiB SPI layout with the stock bootloader: firmware at 0x160000 with a limit of 0xe50000 bytes, one WAN and two LAN sockets and the 2.4 GHz radio of the MT7628AN with the MediaTek driver 4.1.0.0.",
        "The board has no 5 GHz radio and no USB port, so Band Steering, 5 GHz settings, USB/IP, printers and storage are not in the image. The radio driver has 802.11k and 802.11r, but no 802.11v; the switch has no IPTV port, tagged WAN, hardware NAT or hardware IGMP snooping.",
        "No IoT profile: it needs an MT7603E radio.",
    ),
    "TL_C20-V4": (
        "First build, for testing. Only for hardware v4 (HWID 0x0c200004) with the stock TP-Link bootloader, not for v5. 8 MiB flash with firmware at 0x20000 and a limit of 0x760000 bytes, one WAN and four LAN sockets, the 2.4 GHz radio of the MT7628AN with the MediaTek driver 4.1.0.0 and MT7610E 5 GHz.",
        "Every profile folder has the update for the web page and tp_recovery.bin for the TFTP recovery of the stock bootloader.",
        "The board has no USB port. Because of the 8 MiB flash there are no VPN, Shadowsocks, ZeroTier, Stubby, DoH, Privoxy, QoS and CAKE, tcpdump, socat and iperf3. The set is chosen for Zapret2: Zapret2, IPSet, SSH and curl with HTTPS downloads are included; the web page opens only over HTTP. Zapret2 is off by default and needs a strategy and a domain list.",
        "The MT7628 and MT7610E driver pair has been software-tested. The switch has no IPTV port, tagged WAN, hardware NAT or hardware IGMP snooping. No IoT profile: it needs an MT7603E radio.",
    ),
    "K2P": (
        "First build, for testing. Only for hardware A1/A2 with MT7615D and the stock bootloader, not for B1 and not for a K2P with a USB port. 16 MiB SPI flash with firmware at 0xa0000 and a limit of 0xed0000 bytes, one WAN and four LAN sockets.",
        "One MT7615D radio serves 2.4 GHz and 5 GHz with the MediaTek driver, 802.11k/v/r and signal thresholds. The board has no USB port.",
        "No Band Steering and no IoT profile: both need an MT7603E radio. An upgrade through the stock bootloader can erase the settings at the end of the flash.",
    ),
    "MI-R3Gv2": (
        "Xiaomi U-Boot SPI layout with Factory at 0x50000, Firmware at 0x180000 and the board-specific WAN/LAN PHY mapping.",
        "USB/IP and USB printer services are excluded because this board has no USB port.",
    ),
    "RT-AC1200GU": (
        "ASUS Factory EEPROM/MAC offsets, WAN PHY ordering and the MT7603E + MT7612E radio pair.",
        "The physical USB port has USB/IP and USB printer support; Classic includes WAN reassignment.",
    ),
    "SNR-ME1": (
        "SNR Factory/flash layout, WAN PHY mapping, one USB port and the MT7603E + MT7610E radio pair.",
        "Packaging requires a successful MT7610E 5 GHz WNM/802.11v report for every profile.",
    ),
    "MI-4": (
        "Xiaomi NAND layout, WAN PHY 4, two LAN sockets and the MT7603E + MT7612E radio pair.",
        "USB/IP and USB printer services are excluded because this board has no USB port.",
    ),
    "MI-R3G": (
        "First build. Xiaomi NAND layout, WAN PHY 1, two LAN sockets, one USB port and the MT7603E + MT7612E radio pair.",
    ),
    "NEWIFI": (
        "First build. 32 MiB SPI layout, WAN PHY 4, four LAN sockets, two USB ports and the MT7603E + MT7612E radio pair.",
    ),
    "NEWIFI3": (
        "First build. 32 MiB SPI layout, WAN PHY 4, four LAN sockets, one USB port and the MT7603E + MT7612E radio pair.",
    ),
    "A3004NS": (
        "First build. 16 MiB Breed layout with firmware at 0x50000, WAN PHY 0, four LAN sockets, one USB port and the MT7603E + MT7612E radio pair.",
    ),
    "MI-MINI": (
        "16 MiB Padavan layout with firmware at 0x50000, one WAN and two LAN sockets, one USB 2.0 port and the MT7620A + MT7612E radio pair.",
        *MT7620_NOTES,
    ),
    "NEWIFI-MINI": (
        "First build. 16 MiB Padavan layout with firmware at 0x50000, one WAN and two LAN sockets, one USB 2.0 port and the MT7620A + MT7612E radio pair.",
        *MT7620_NOTES,
    ),
    "RT-N14U": (
        "First build, for testing. 16 MiB Padavan layout with firmware at 0x50000 and a limit of 0xf70000 bytes, one WAN and four LAN sockets, one USB 2.0 port and one MT7620N radio for 2.4 GHz.",
        "Repeater: the router can take its Internet from 2.4 GHz Wi-Fi; every socket then serves the LAN.",
        MT7620_NOTES[1],
        "No 5 GHz, Band Steering or IoT profile. The radio has no 802.11k/v/r, and the switch driver has no IPTV port, tagged WAN, hardware NAT or hardware IGMP snooping; the pages do not offer them.",
        "The router has 64 MiB of RAM. Enable only the services that you need.",
    ),
    "MI-3": (
        "First build. For the factory 128 MiB NAND: firmware at 0x600000, the stock kernel at 0x200000 stays read-only, WAN on switch port 0, two LAN sockets, one USB 2.0 port and the MT7620A + MT7612E radio pair.",
        "The NAND driver of Padavan 3.4 was ported to Linux 4.4. Its bad block handling was tested only on a simulated chip.",
        *MT7620_NOTES,
    ),
    "MI3-SPI": (
        "First build. Only for routers whose NAND was replaced by 16 MiB SPI flash: Padavan layout with firmware at 0x50000, WAN on switch port 0, two LAN sockets, one USB 2.0 port and the MT7620A + MT7612E radio pair.",
        *MT7620_NOTES,
    ),
}


def profile_notes(model, profile):
    if profile == "Standard" and "Performance" in board(model)["profiles"]:
        return SIZE_NOTES
    return PROFILE_NOTES[profile]


def image_suffix(model):
    return ".bin" if board(model)["image_format"] == "tplink-v3" else ".trx"


def public_profile_files(profile, verified):
    image, = (name for name in verified if name.endswith((".trx", ".bin")) and name != RECOVERY)
    config = Path(image).with_suffix(".config").name
    files = {
        f"{profile}/{config if name == 'firmware.effective.config' else name}": content
        for name, content in verified.items()
    }
    text = (
        f"# {profile} firmware\n\n**{NOTICE}**\n\n"
        f"- Firmware image: `{image}`\n"
        + (f"- Image for the TFTP recovery of the stock bootloader: `{RECOVERY}`\n" if RECOVERY in verified else "") +
        f"- Build configuration: `{config}`\n\n"
        "Read the [installation instructions](../Instructions.md) and verify "
        "the archive checksums before installing the firmware.\n"
    )
    if profile == "IoT":
        text += "\n[Українська інструкція IoT](RA2-UK.md) · [English IoT guide](RA2-EN.md)\n"
    files[f"{profile}/Інструкція.md"] = text.encode("utf-8")
    return files


def verified_files(folder, profile, revision, model):
    suffix = image_suffix(model)
    image, = folder.glob(f"{model}_*{suffix}")
    names = [image.name, "firmware.effective.config", "kernel.effective.config", *CONFIG_EVIDENCE_REPORTS]
    if suffix == ".bin":
        names.append(RECOVERY)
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
        raise ValueError(f"{profile}: image audit does not match the image")
    if RECOVERY in files and audit.get("recovery_sha256") != hashlib.sha256(files[RECOVERY]).hexdigest():
        raise ValueError(f"{profile}: image audit does not match the recovery file")
    reports = MODELS[model][2]
    if "WR_BAND_STEERING" in board(model)["excluded"]:
        reports = tuple(name for name in reports
                        if name not in ("steering-status.json", "band-steering-image.json"))
    for report in ("image.json", "build.txt", "toolchain-sha256.txt", *reports):
        report_path = folder / report
        if not report_path.is_file():
            raise ValueError(f"{profile}: required image report is missing: {report}")
        files[report] = report_path.read_bytes()
    # A kernel without symbol names: this file names the addresses of its crash log.
    symbols = folder / "System.map.txt"
    if symbols.is_file():
        files[symbols.name] = symbols.read_bytes()
    versions = json.loads(files["shared-service-versions.json"])
    if versions.get("board") != model or versions.get("success") is not True:
        raise ValueError(f"{profile}: shared service version report failed for {model}")
    config_validation = json.loads(files["firmware-config-validation.json"])
    config_check = json.loads(files["firmware-config-checks.json"])
    target_busybox = json.loads(files["target-busybox-audit.json"])
    if (config_validation.get("status"), config_validation.get("source_sha"),
            config_validation.get("product"), config_validation.get("profile")) != (
            "validated", revision, model, profile):
        raise ValueError(f"{profile}: manual config validation does not match the board/profile/revision")
    if (config_check.get("product"), config_check.get("passed"),
            config_check.get("effective_config_sha256")) != (
            model, True, hashlib.sha256(files["firmware.effective.config"]).hexdigest()):
        raise ValueError(f"{profile}: effective config differs from the Kconfig validation report")
    if (target_busybox.get("image_identity", {}).get("model") != model
            or target_busybox.get("success") is not True
            or target_busybox.get("checks", {}).get("manual_config_propagation") is not True):
        raise ValueError(f"{profile}: exact-image BusyBox/manual-config audit failed")
    if config_validation.get("override_file") is not None:
        config_hash = config_validation["override_file"].get("sha256")
        if not config_hash or len(config_hash) != 64:
            raise ValueError(f"{profile}: custom config source hash is missing")
    if "wifi-5g-wnm-image.json" in files:
        wnm_report = json.loads(files["wifi-5g-wnm-image.json"])
        if wnm_report.get("model") != model or wnm_report.get("success") is not True:
            raise ValueError(f"{profile}: board 5 GHz 802.11v image gate did not pass for {model}")
    if "recipient-binding.json" in files:
        binding = json.loads(files["recipient-binding.json"])
        parity = json.loads(files["kernel-parity.json"])
        if binding.get("board") != model or parity.get("board") != model or parity.get("success") is not True:
            raise ValueError(f"{profile}: WR1200JS recipe parity report failed for {model}")
    wan_audit = json.loads(files["wan-web-image.json"])
    if wan_audit.get("schema") != 1 or wan_audit.get("success") is not True:
        raise ValueError(f"{profile}: WAN WebUI image verification failed")
    if profile in ("SQM", "IoT"):
        report = "cake-image.json" if profile == "SQM" else "iot-classic.json"
        files[report] = (folder / report).read_bytes()
        if model != "RT-AC1200GU":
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
    files[f"{model}-Classic-{profile}-{revision[:8]}{suffix}"] = files.pop(image.name)
    return files, digest


def package(root, output, revision, model='RT-AC1200GU', release_directory=None, build_number=None, profile="All"):
    title, document, _, release_tag_prefix, previous_build = MODELS[model]
    profiles, excluded = board(model)["profiles"], board(model)["excluded"]
    if profile != "All":
        if profile not in profiles:
            raise ValueError(f"{model}: unsupported profile {profile}")
        profiles = [profile]
    if previous_build:
        previous_tag = release_tag_prefix + previous_build.rsplit("#", 1)[1]
        previous_tag = PUBLISHED_REVISIONS.get(previous_tag, previous_tag)
        changes = (f"Changes compared with [{previous_build}](https://github.com/Andrzej1973/padavan-classic-builder/"
                   f"compare/{previous_tag}...{revision}).")
    else:
        changes = ("First build for this board. The baseline is the board definition of SDK "
                   "c25283e915a2a00a763774dd255b14aff997285e or its repository overlay.")
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("Expected the complete build source Git SHA")
    files = {}
    seen = set()
    for profile in profiles:
        verified, digest = verified_files(root / profile, profile, revision, model)
        if digest in seen:
            raise ValueError(f"{profile}: duplicate image")
        seen.add(digest)
        files.update(public_profile_files(profile, verified))
        if profile == "IoT":
            guides = Path(__file__).resolve().parents[1] / "docs"
            for language in ("EN", "UK"):
                guide_path = guides / f"WR1200JS-RA2-USER-GUIDE-{language}.md"
                if not guide_path.is_file():
                    raise ValueError(f"IoT: missing {language} ra2 guide")
                files[f"IoT/RA2-{language}.md"] = guide_path.read_bytes()
    files["README.md"] = (
        f"# {title} Classic\n\n**{NOTICE}**\n\nBuild revision: `{revision}`.\n\n"
        + " ".join(f"{profile}: {profile_notes(model, profile)[0]}." for profile in profiles) + "\n\n"
        "Only software validation was performed. Stock loader acceptance and hardware operation remain unverified.\n"
    ).encode()
    guide = Path(__file__).resolve().parents[1] / "docs" / document
    instructions = guide.read_text(encoding="utf-8").split("## Using the Classic profiles", 1)[1]
    if NOTICE not in instructions:
        raise ValueError("Instructions must carry the hardware testing label")
    guide_title = "ASUS" if model == "RT-AC1200GU" else title
    files["Instructions.md"] = (f"# Using the {guide_title} Classic profiles" + instructions).encode()
    packer = Path(__file__).with_name("package-wr1200js-release.py")
    package_helpers = runpy.run_path(str(packer))
    reports = [json.loads(files[f"{profile}/shared-service-versions.json"])
               for profile in profiles]
    for name, data in package_helpers["dependency_notices"](packer.parent.parent, reports).items():
        files[f"Notices/{name}"] = data
    files["SHA256SUMS"] = package_helpers["checksum_manifest"](files)
    epoch = int(subprocess.check_output(
        ["git", "-C", str(packer.parent.parent), "show", "-s", "--format=%ct", revision], text=True
    ))
    package_helpers["write_release_zip"](output, files, sorted(files), time.gmtime(epoch)[:6])
    if release_directory is not None:
        if not isinstance(build_number, str) or not re.fullmatch(r"[1-9][0-9]{0,5}", build_number):
            raise ValueError("Release metadata requires a valid firmware build number")
        release_directory.mkdir(parents=True, exist_ok=False)
        archive_sha = hashlib.sha256(output.read_bytes()).hexdigest()
        notes = [
            f"# {title} Padavan Classic build {build_number}",
            "",
            f"**{NOTICE}**",
            "",
            f"Build revision {revision}.",
            "Toolchain release toolchain-source-ssp-v1.",
            f"Toolchain archive SHA-256 {TOOLCHAIN_SHA256}.",
            "",
            changes,
            ("The selected profile was built from this revision with toolchain-source-ssp-v1."
             if len(profiles) == 1 else
             f"All {COUNTS[len(profiles)]} profiles were rebuilt from this main revision with toolchain-source-ssp-v1."),
            *BOARD_CHANGES.get(model, SHARED_CHANGES),
            *([] if "DOH" in excluded else ["The DoH package is linked with the stack-protection runtime from the SSP toolchain."]),
            "Every profile ZIP contains its service-version report generated from the final ROMFS.",
            "The ZIP records the toolchain receipt for each profile and includes SHA-256 for each image.",
            "Every profile folder contains the shared-service version report generated from its final ROMFS.",
            f"Profiles: {', '.join(profiles)}. Board-specific services were checked in the selected images.",
            "",
            *(profile_notes(model, profile)[1] for profile in profiles),
            *([] if "WR_BAND_STEERING" in excluded else
              ["- Band Steering is included in both radio drivers, the service and Classic WebUI."]),
            *(["- The 5 GHz 802.11v BSS Transition Management implementation and factory-off Classic control are verified by the per-profile image report."]
              if "wifi-5g-wnm-image.json" in MODELS[model][2] else []),
        ]
        if "recipient-binding.json" in MODELS[model][2]:
            notes.append("- Services, drivers and Classic WebUI come from the WR1200JS recipe of the same revision; "
                         "the profile folders list the kernel options and source files bound to this board.")
        if "usbip-settings.json" in MODELS[model][2] and model not in BOARD_CHANGES:
            notes.append("- NTFS-3G is updated to 2026.12.17.")
        notes.extend(f"- Board-specific: {item}" for item in BOARD_RELEASE_NOTES[model])
        notes.extend(["", f"ZIP SHA-256 {archive_sha}.", ""])
        checksums = {}
        with zipfile.ZipFile(output) as package:
            for profile in profiles:
                names = [name for name in package.namelist()
                         if name.startswith(profile + "/") and name.endswith(image_suffix(model))
                         and not name.endswith(RECOVERY)]
                if len(names) != 1:
                    raise ValueError(f"{profile}: expected one image in the verified release ZIP")
                checksums[profile] = hashlib.sha256(package.read(names[0])).hexdigest()
                notes.append(f"- {profile} {image_suffix(model)[1:].upper()} SHA-256 {checksums[profile]}.")
        metadata = {
            "build": build_number, "revision": revision, "archive": output.name,
            "archive_sha256": archive_sha, "trx_sha256": checksums,
            "toolchain_release": "toolchain-source-ssp-v1", "toolchain_archive_sha256": TOOLCHAIN_SHA256,
            "hardware_tested": False, "prerelease": False,
            "tag": release_tag_prefix + build_number,
            "title": f"{title} Padavan Classic build {build_number} (NOT TESTED ON HARDWARE)",
        }
        (release_directory / "release-notes.md").write_text("\n".join(notes), encoding="utf-8")
        (release_directory / "release.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("staging", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("revision")
    parser.add_argument("--model", choices=MODELS, default="RT-AC1200GU")
    parser.add_argument("--release-directory", type=Path)
    parser.add_argument("--build-number")
    parser.add_argument("--profile", choices=["All", *PROFILE_NOTES], default="All")
    args = parser.parse_args()
    package(args.staging, args.output, args.revision, args.model, args.release_directory, args.build_number, args.profile)
