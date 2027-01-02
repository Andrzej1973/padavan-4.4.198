#!/usr/bin/env python3
"""List buildable models and validate a Classic profile."""
import argparse
import json
import re
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".internal/firmware/boards"))
from board_catalog import catalog, describe, read_registry


def select(entries, model, profile):
    for entry in entries:
        if model == entry["id"]:
            if profile != "All" and profile not in entry["profiles"]:
                raise ValueError(f"{model} supports {', '.join(entry['profiles'])}")
            return {**entry, "profile": profile}
    raise ValueError(f"Unknown or unavailable board: {model}")


PROFILE_GUIDE = "docs/ROUTER-PROFILES.md"
PROFILE_SUMMARIES = {
    "Standard": "Classic baseline with the board's configured features.",
    "SQM": "Classic with CAKE/SQM included and disabled by default.",
    "IoT": "Classic with a separate 2.4 GHz IoT network on ra2.",
    "Performance": "The services of Standard, compiled for speed instead of size.",
}


SERVICE_LABELS = {
    "INCLUDE_AMNEZIAWG": "AmneziaWG",
    "INCLUDE_CURL": "curl",
    "INCLUDE_DOH": "DNS over HTTPS",
    "INCLUDE_DROPBEAR": "Dropbear SSH",
    "INCLUDE_HTTPS": "HTTPS administration",
    "INCLUDE_IPSET": "IPSet",
    "INCLUDE_IPERF3": "iperf3",
    "INCLUDE_PRIVOXY": "Privoxy",
    "INCLUDE_QUIC": "QUIC",
    "INCLUDE_SSLOCAL": "Shadowsocks SOCKS client",
    "INCLUDE_SSREDIR": "Shadowsocks transparent client",
    "INCLUDE_STUBBY": "Stubby DNS over TLS",
    "INCLUDE_UVC": "USB cameras",
    "INCLUDE_AUDIO": "USB audio",
    "INCLUDE_USBIP": "USB/IP",
    "INCLUDE_WIREGUARD": "WireGuard",
    "INCLUDE_WR_BAND_STEERING": "Band Steering",
    "INCLUDE_ZAPRET2": "Zapret2",
    "INCLUDE_ZEROTIER": "ZeroTier",
}

def markdown(entries, prefix=""):
    platform_by_id = {board["id"]: board["platform"] for board in read_registry()["boards"]}
    lines = ["| Model | Builder ID | Platform | Profiles | Linux | Registry status |", "| --- | --- | --- | --- | --- | --- |"]
    for entry in entries:
        profiles = ", ".join(
            f"[{profile}]({prefix}{PROFILE_GUIDE}#{entry['id']}-{profile.lower()})"
            for profile in entry["profiles"]
        )
        evidence = entry["profile_evidence"]
        if evidence:
            profiles += f"; [{evidence['label']}]({evidence['url']})"
        lines.append(f"| {entry['model']} | `{entry['id']}` | {platform_by_id[entry['id']]} | {profiles} | {entry['kernel']} | `{entry['status']}` |")
    return "\n".join(lines)


def check_development_boards(development_boards, registered_ids):
    seen = set(registered_ids)
    for board in development_boards:
        model_id = board.get("id", "")
        guide = Path(board.get("documentation", ""))
        target = (ROOT / guide).resolve()
        if (not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", model_id) or model_id in seen
                or not board.get("name") or not board.get("platform")
                or not re.fullmatch(r"4\.4\.[0-9]+", board.get("linux", ""))
                or guide.is_absolute() or ".." in guide.parts
                or not target.is_relative_to(ROOT) or not target.is_file()):
            raise ValueError(f"Invalid development board: {model_id}")
        seen.add(model_id)


def profile_guide(entries):
    lines = [
        "# Router profiles",
        "",
        "These lists show build selections from the board configurations. The firmware",
        "ZIP includes the effective build configuration for its exact revision.",
        "A selected service can still require activation in Classic WebUI.",
    ]
    configurations = {board["id"]: board.get("profile_configs", {})
                      for board in read_registry()["boards"]}
    for entry in entries:
        board = entry["id"]
        lines.extend(["", f"## {entry['model']}", "",
                      f"Builder ID: `{board}` · Linux {entry['kernel']}", "",
                      "```sh",
                      f"gh workflow run padavan-classic-builder.yml -f model={board} -f profile=All",
                      "```"])
        profiles_by_config = {}
        for profile in entry["profiles"]:
            config = configurations[board].get(profile, entry["config"])
            profiles_by_config.setdefault(config, []).append(profile)
            lines.extend(["", f"### {board}-{profile.lower()}", "", PROFILE_SUMMARIES[profile], "",
                          f"[Source build configuration](../{config})", "",
                          "```sh",
                          f"gh workflow run padavan-classic-builder.yml -f model={board} -f profile={profile}",
                          "```"])
        for config, profiles in profiles_by_config.items():
            selected = sorted({
                line.removeprefix("CONFIG_FIRMWARE_").removesuffix("=y")
                for line in (ROOT / config).read_text(encoding="utf-8").splitlines()
                if line.startswith(("CONFIG_FIRMWARE_INCLUDE_", "CONFIG_FIRMWARE_ENABLE_"))
                and line.endswith("=y") and line != "CONFIG_FIRMWARE_INCLUDE_SQM=y"
            })
            services = sorted(SERVICE_LABELS[key] for key in selected if key in SERVICE_LABELS)
            if services:
                lines.extend(["", f"**Selected services and features for {', '.join(profiles)}**",
                              "", ", ".join(services) + "."])
            lines.extend(["", "**Enabled selectors in the source configuration**", "",
                          ", ".join(f"`{option}`" for option in selected) + "."])
    return "\n".join(lines) + "\n"


def sync_readmes(entries, development_boards, update):
    start = "<!-- BEGIN GENERATED BOARD CATALOG -->"
    end = "<!-- END GENERATED BOARD CATALOG -->"
    changes = {}
    for path in (ROOT / "README.md", ROOT / "builder/README.md"):
        prefix = "../" if path.parent.name == "builder" else ""
        development = []
        for board in development_boards:
            development.append(
                f"**{board['name']} ({board['hardware']['soc']})** — Linux {board['linux']} port in development. "
                f"[Port status]({prefix}{board['documentation']})."
            )
        registry = read_registry()
        registry_boards = registry.get("boards", [])
        enabled_count = sum(board.get("build_enabled") is True for board in registry_boards)
        disabled_count = len(registry_boards) - enabled_count
        summary = (
            f"**Board registry:** {len(registry_boards)} records; "
            f"{enabled_count} build-enabled; {disabled_count} not build-enabled; "
            f"{len(development_boards)} in development. "
            f"Source: [boards.json]({prefix}.internal/firmware/boards/boards.json)."
        )
        content_block = "\n\n".join([summary, markdown(entries, prefix), *development])
        block = f"{start}\n{content_block}\n{end}"
        content = path.read_text(encoding="utf-8")
        if content.count(start) != 1 or content.count(end) != 1 or content.index(start) >= content.index(end):
            raise ValueError(f"{path.relative_to(ROOT)} has invalid catalog markers")
        current = content[content.index(start):content.index(end) + len(end)]
        if current != block:
            if not update:
                raise ValueError(f"{path.relative_to(ROOT)} catalog differs from the build registries; run update-readme")
            changes[path] = content.replace(current, block, 1)
    guide_path = ROOT / PROFILE_GUIDE
    guide = profile_guide(entries)
    if not guide_path.exists() or guide_path.read_text(encoding="utf-8") != guide:
        if not update:
            raise ValueError(f"{PROFILE_GUIDE} differs from the build configurations; run update-readme")
        changes[guide_path] = guide
    for path, content in changes.items():
        path.write_text(content, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    listing = sub.add_parser("list")
    listing.add_argument("--markdown", action="store_true")
    sub.add_parser("check-readme")
    sub.add_parser("update-readme")
    details = sub.add_parser("describe")
    details.add_argument("model")
    validate = sub.add_parser("validate")
    validate.add_argument("model")
    validate.add_argument("profile")
    args = parser.parse_args()
    entries = list(catalog())
    registry = json.loads((ROOT / ".internal/firmware/boards/boards.json").read_text(encoding="utf-8"))
    development_boards = registry.get("development_boards", [])
    try:
        check_development_boards(development_boards, (board["id"] for board in registry["boards"]))
    except ValueError as error:
        parser.error(str(error))
    if args.command in ("check-readme", "update-readme"):
        try:
            sync_readmes(entries, development_boards, update=args.command == "update-readme")
        except ValueError as error:
            parser.error(str(error))
    elif args.command == "validate":
        if any(board["id"] == args.model for board in development_boards):
            parser.error(f"{args.model} is in development and has no buildable firmware profiles")
        try:
            print(json.dumps(select(entries, args.model, args.profile)))
        except ValueError as error:
            parser.error(str(error))
    elif args.command == "describe":
        entry = next((entry for entry in entries if entry["id"] == args.model), None)
        if entry is None:
            parser.error(f"Unknown or unavailable board: {args.model}")
        print(json.dumps(describe(entry), indent=2))
    elif args.markdown:
        print(markdown(entries))
    else:
        print(json.dumps(entries, indent=2))


if __name__ == "__main__":
    main()
