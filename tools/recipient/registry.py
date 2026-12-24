#!/usr/bin/env python3
"""MT7621 boards that receive the WR1200JS recipe, and their C board macros."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BOARDS = json.loads(Path(__file__).with_name("boards.json").read_text(encoding="utf-8"))
# SNR-ME1 (MT7610E) keeps its own workflow and shares only the board macro.
BOARD_MACROS = {"WR1200JS": "BOARD_WR1200JS", "SNR-ME1": "BOARD_SNRME1",
                **{name: board["macro"] for name, board in BOARDS.items()}}


def board(product):
    try:
        entry = dict(BOARDS[product])
    except KeyError:
        raise SystemExit(f"Unknown recipient board: {product}") from None
    entry["product"] = product
    entry["limit"] = int(entry["firmware_limit"], 16)
    entry["config"] = ROOT / "configs.build" / (entry["id"] + ".config")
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
