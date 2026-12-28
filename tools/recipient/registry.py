#!/usr/bin/env python3
"""Boards that receive the WR1200JS recipe, and their C board macros."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECIPIENT_REGISTRY = Path("tools/recipient/boards.json")


def read_recipient_registry(root=ROOT):
    """Read the recipe records used by recipient tools and bundle selection."""
    path = root / RECIPIENT_REGISTRY
    return json.loads(path.read_text(encoding="utf-8"))


BOARDS = read_recipient_registry()
BOARD_CONFIGS = {
    entry["id"]: entry["config"]
    for entry in json.loads((ROOT / "boards.json").read_text(encoding="utf-8"))["boards"]
}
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
    entry.setdefault("linux", "4.4.198")
    # Services that this board leaves out by an owner decision.
    entry.setdefault("excluded", [])
    entry["limit"] = int(entry["firmware_limit"], 16)
    config = BOARD_CONFIGS.get(entry["id"])
    if not config:
        raise SystemExit(f"Missing config in the board catalog for {product}")
    path = Path(config)
    if path.is_absolute() or ".." in path.parts:
        raise SystemExit(f"Invalid config path in the board catalog for {product}")
    entry["config"] = ROOT / path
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
