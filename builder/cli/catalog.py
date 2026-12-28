#!/usr/bin/env python3
"""List buildable models and validate a Classic profile."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".internal/firmware/boards"))
from board_catalog import catalog, describe


def select(entries, model, profile):
    for entry in entries:
        if model == entry["id"]:
            if profile != "All" and profile not in entry["profiles"]:
                raise ValueError(f"{model} supports {', '.join(entry['profiles'])}")
            return {**entry, "profile": profile}
    raise ValueError(f"Unknown or unavailable board: {model}")


def markdown(entries):
    lines = ["| Model | Builder ID | Profiles | Linux |", "| --- | --- | --- | --- |"]
    for entry in entries:
        profiles = ", ".join(entry["profiles"])
        lines.append(f"| {entry['model']} | `{entry['id']}` | {profiles} | {entry['kernel']} |")
    return "\n".join(lines)


def sync_readmes(entries, development_boards, update):
    start = "<!-- BEGIN GENERATED BOARD CATALOG -->"
    end = "<!-- END GENERATED BOARD CATALOG -->"
    active_ids = {entry["id"] for entry in entries}
    for board in development_boards:
        if not (ROOT / board["documentation"]).is_file() or board["id"] in active_ids:
            raise ValueError(f"Invalid development board: {board['id']}")
    changes = {}
    for path in (ROOT / "README.md", ROOT / "builder/README.md"):
        development = []
        for board in development_boards:
            prefix = "" if path.parent == ROOT else "../"
            development.append(
                f"**{board['name']} ({board['soc']})** — Linux {board['kernel']} port in development. "
                f"[Port status]({prefix}{board['documentation']})."
            )
        content_block = "\n\n".join([markdown(entries), *development])
        block = f"{start}\n{content_block}\n{end}"
        content = path.read_text(encoding="utf-8")
        if content.count(start) != 1 or content.count(end) != 1 or content.index(start) >= content.index(end):
            raise ValueError(f"{path.relative_to(ROOT)} has invalid catalog markers")
        current = content[content.index(start):content.index(end) + len(end)]
        if current != block:
            if not update:
                raise ValueError(f"{path.relative_to(ROOT)} catalog differs from the build registries; run update-readme")
            changes[path] = content.replace(current, block, 1)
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
    registry = json.loads((ROOT / "boards.json").read_text(encoding="utf-8"))
    development_boards = registry.get("development_boards", [])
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
