#!/usr/bin/env python3
"""List buildable models and validate a Classic profile."""
import argparse
import json
from pathlib import Path
import subprocess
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    listing = sub.add_parser("list")
    listing.add_argument("--markdown", action="store_true")
    sub.add_parser("check-readme")
    details = sub.add_parser("describe")
    details.add_argument("model")
    validate = sub.add_parser("validate")
    validate.add_argument("model")
    validate.add_argument("profile")
    args = parser.parse_args()
    entries = list(catalog())
    if args.command == "check-readme":
        expected = subprocess.check_output(
            [sys.executable, "-B", __file__, "list", "--markdown"], text=True
        )
        readme = (ROOT / "builder/README.md").read_text(encoding="utf-8")
        block = (
            "<!-- BEGIN GENERATED BOARD CATALOG -->\n"
            + expected
            + "<!-- END GENERATED BOARD CATALOG -->"
        )
        if block not in readme:
            parser.error("Builder README catalog differs from the build registries")
    elif args.command == "validate":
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
        print("| Model | Builder ID | Profiles | Linux |")
        print("| --- | --- | --- | --- |")
        for entry in entries:
            profiles = ", ".join(entry["profiles"])
            print(f"| {entry['model']} | `{entry['id']}` | {profiles} | {entry['kernel']} |")
    else:
        print(json.dumps(entries, indent=2))


if __name__ == "__main__":
    main()
