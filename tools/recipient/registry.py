#!/usr/bin/env python3
"""Boards that receive the WR1200JS recipe, and their C board macros."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
def read_board_catalog(root=ROOT):
    return json.loads((root / ".internal/firmware/boards/boards.json").read_text(encoding="utf-8"))["boards"]


def read_development_boards(root=ROOT):
    """Ports whose images are built for testing only; Builder does not offer them."""
    registry = json.loads((root / ".internal/firmware/boards/boards.json").read_text(encoding="utf-8"))
    return [entry for entry in registry.get("development_boards", []) if "recipient" in entry]


def read_recipient_registry(root=ROOT):
    """Expose the legacy product-keyed recipe records from the board catalog."""
    return recipes_by_product(entry for entry in read_board_catalog(root) if entry["recipe"] == "recipient")


def recipes_by_product(entries):
    recipes = {}
    for entry in entries:
        recipe = dict(entry["recipient"])
        product = recipe.pop("product")
        if product in recipes:
            raise ValueError(f"Duplicate recipient product: {product}")
        recipes[product] = {"id": entry["id"], **recipe}
    return recipes


BOARDS = read_recipient_registry()
# The boards of the catalog and the ports in development.
BUILDABLE = {**BOARDS, **recipes_by_product(read_development_boards())}
BOARD_CONFIGS = {entry["id"]: entry["config"] for entry in read_board_catalog() + read_development_boards()}
BOARD_MACROS = {"WR1200JS": "BOARD_WR1200JS",
                **{name: board["macro"] for name, board in BUILDABLE.items()}}


def board(product):
    try:
        entry = dict(BUILDABLE[product])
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
    entry.setdefault("romfs_only", False)
    entry["limit"] = int(entry["firmware_limit"], 16)
    entry.setdefault("image_format", "uimage")
    config = BOARD_CONFIGS.get(entry["id"])
    if not config:
        raise SystemExit(f"Missing config in the board catalog for {product}")

    def config_path(name):
        path = Path(name)
        if path.is_absolute() or ".." in path.parts:
            raise SystemExit(f"Invalid config path in the board catalog for {product}")
        return ROOT / path
    entry["config"] = config_path(config)
    # Profiles that need more than another CAKE selection have their own file.
    entry["profile_configs"] = {name: config_path(path) for name, path in entry.get("profile_configs", {}).items()}
    if not set(entry["profile_configs"]) <= set(entry["profiles"]):
        raise SystemExit(f"{product} has a config for an unknown profile")
    return entry


def profile_config(target, profile):
    """The build configuration of one profile."""
    return target["profile_configs"].get(profile, target["config"])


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
        print("\n".join(BUILDABLE))
