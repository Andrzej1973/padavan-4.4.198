#!/usr/bin/env python3
"""Boards that receive the WR1200JS recipe, and their C board macros."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BOARDS = json.loads(Path(__file__).with_name("boards.json").read_text(encoding="utf-8"))
BOARD_MACROS = {"WR1200JS": "BOARD_WR1200JS",
                **{name: board["macro"] for name, board in BOARDS.items()}}


def board(product):
    try:
        entry = dict(BOARDS[product])
    except KeyError:
        raise SystemExit(f"Unknown recipient board: {product}") from None
    entry["product"] = product
    entry.setdefault("soc", "MT7621")
    entry.setdefault("profiles", ["Standard", "SQM", "IoT"])
    entry.setdefault("radio_5g", "MT7612E")
    if not entry.get("linux"):
        raise SystemExit(f"Recipient board {product} has no Linux version in the registry")
    # Services that this board leaves out by an owner decision.
    entry.setdefault("excluded", [])
    entry["limit"] = int(entry["firmware_limit"], 16)
    catalogue = json.loads((ROOT / "boards.json").read_text(encoding="utf-8"))
    matches = [record["config"] for record in catalogue["boards"] if record["id"] == entry["id"]]
    if len(matches) != 1:
        raise SystemExit(f"Expected one board catalog entry for {product}")
    path = (ROOT / matches[0]).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        raise SystemExit(f"Invalid board configuration for {product}")
    entry["config"] = path
    return entry


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--has", help="succeed only for a registered board macro")
    parser.add_argument("--get", nargs=2, metavar=("PRODUCT", "FIELD"))
    args = parser.parse_args()
    if args.has:
        raise SystemExit(0 if args.has in BOARD_MACROS else 2)
    if args.get:
        print(board(args.get[0])[args.get[1]])
    else:
        print("\n".join(BOARDS))
