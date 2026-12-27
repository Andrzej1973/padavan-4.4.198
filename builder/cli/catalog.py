#!/usr/bin/env python3
"""List buildable models and validate a Classic profile."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/recipient"))
from registry import BOARDS, board as recipient_board


def catalog():
    source = json.loads((ROOT / "boards.json").read_text(encoding="utf-8"))
    by_id = {board["id"]: key for key, board in BOARDS.items()}
    for entry in source["boards"]:
        if not entry["build_enabled"]:
            continue
        if entry["recipe"] == "wr1200js":
            product = "WR1200JS"
            profiles = ["Standard", "SQM", "IoT"]
            kernel = "4.4.302"
        else:
            product = by_id[entry["id"]]
            recipe = recipient_board(product)
            profiles = recipe["profiles"]
            kernel = recipe["linux"]
        yield dict(id=entry["id"], model=entry["name"], product=product,
                   profiles=profiles, kernel=kernel, status=entry["status"])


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
    validate = sub.add_parser("validate")
    validate.add_argument("model")
    validate.add_argument("profile")
    args = parser.parse_args()
    entries = list(catalog())
    if args.command == "check-readme":
        expected = subprocess.check_output(
            [sys.executable, "-B", __file__, "list", "--markdown"], text=True
        )
        block = (
            "<!-- BEGIN GENERATED BOARD CATALOG -->\n"
            + expected
            + "<!-- END GENERATED BOARD CATALOG -->"
        )
        for path in ("README.md", "builder/README.md"):
            if block not in (ROOT / path).read_text(encoding="utf-8"):
                parser.error(f"{path} catalog differs from the build registries")
    elif args.command == "validate":
        try:
            print(json.dumps(select(entries, args.model, args.profile)))
        except ValueError as error:
            parser.error(str(error))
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
