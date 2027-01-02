#!/usr/bin/env python3
"""Compatibility adapter from the canonical board catalog to recipient build inputs."""
import argparse
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ADMISSION_FIELDS = {
    "build_enabled", "bundle", "documentation", "name", "profile_evidence",
    "recipe", "status",
}


def read_catalog(root=ROOT):
    """Read the only maintained board description."""
    return json.loads(
        (root / ".internal/firmware/boards/boards.json").read_text(encoding="utf-8")
    )


def recipe_record(entry):
    """Adapt one canonical record to the historical recipe API without storing a second record."""
    recipe = {key: value for key, value in entry.items()
              if key not in ADMISSION_FIELDS and key not in {"hardware", "platform"}}
    recipe.update(entry.get("hardware", {}))
    recipe["soc"] = entry.get("platform", recipe.get("soc", "MT7621"))
    recipe["product"] = entry["product"]
    recipe["config"] = entry["config"]
    return recipe


def recipes_by_product(entries):
    recipes = {}
    for entry in entries:
        recipe = recipe_record(entry)
        product = recipe.pop("product")
        if product in recipes:
            raise ValueError(f"Duplicate firmware product ID: {product}")
        recipes[product] = recipe
    return recipes


def read_board_catalog(root=ROOT):
    return read_catalog(root)["boards"]


def read_development_boards(root=ROOT):
    """Ports in development with a complete recipe description, not Builder admission."""
    return [entry for entry in read_catalog(root).get("development_boards", [])
            if entry.get("product") and entry.get("macro")]


def read_recipient_registry(root=ROOT):
    """Expose active recipient recipes by firmware product ID."""
    return recipes_by_product(
        entry for entry in read_board_catalog(root) if entry.get("recipe") == "recipient"
    )


BOARDS = read_recipient_registry()
# Development ports may be prepared by their platform workflow but are not Builder-selectable.
BUILDABLE = {**BOARDS, **recipes_by_product(read_development_boards())}
BOARD_CONFIGS = {
    entry["id"]: entry["config"]
    for entry in read_board_catalog() + read_development_boards()
}
BOARD_MACROS = {
    "WR1200JS": "BOARD_WR1200JS",
    **{product: entry["macro"] for product, entry in BUILDABLE.items()},
}


def board(product):
    """Return one recipe record with validated, absolute configuration paths."""
    try:
        entry = dict(BUILDABLE[product])
    except KeyError:
        raise SystemExit(f"Unknown recipient board: {product}") from None
    entry["product"] = product
    entry.setdefault("soc", "MT7621")
    entry.setdefault("profiles", ["Standard", "SQM", "IoT"])
    entry.setdefault("radio_5g", "MT7612E")
    entry.setdefault("excluded", [])
    entry.setdefault("image_format", "uimage")
    if os.environ.get("R4CM_BREED_CANDIDATE") == "true":
        if product != "MI-4C":
            raise SystemExit("The Breed candidate is only available for MI-4C")
        entry["firmware_limit"] = "0xf70000"
        entry["layout_override"] = "mi-4c-breed-layout.dtsi"
    entry["limit"] = int(entry["firmware_limit"], 16)

    def config_path(name):
        path = Path(name)
        if path.is_absolute() or ".." in path.parts:
            raise SystemExit(f"Invalid config path in the board catalog for {product}")
        return ROOT / path

    entry["config"] = config_path(entry["config"])
    entry["profile_configs"] = {
        name: config_path(path) for name, path in entry.get("profile_configs", {}).items()
    }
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
