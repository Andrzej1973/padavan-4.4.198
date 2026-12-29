"""Adapt the active build registries to the Builder catalog."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/recipient"))
from registry import BOARDS, board as recipient_board


def catalog():
    source = json.loads((ROOT / ".internal/firmware/boards/boards.json").read_text(encoding="utf-8"))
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
                   profiles=profiles, kernel=kernel, status=entry["status"],
                   config=entry["config"], profile_evidence=entry.get("profile_evidence"),
                   release_tag_prefix=entry["bundle"]["release_tag_prefix"])


def describe(entry):
    """Report board metadata without changing recipe inputs."""
    source = next(board for board in json.loads(
        (ROOT / ".internal/firmware/boards/boards.json").read_text(encoding="utf-8")
    )["boards"] if board["id"] == entry["id"])
    if source["recipe"] == "wr1200js":
        recipe = source["hardware"]
        limit = int(recipe["firmware_limit"], 16)
    else:
        recipe = recipient_board(entry["product"])
        limit = recipe["limit"]
    flash_type = recipe.get("flash_type")
    if flash_type is None and recipe.get("nand") is True:
        flash_type = "nand"
    return {
        **{key: value for key, value in entry.items() if key != "profile_evidence"},
        "schema_version": 1,
        "manufacturer": entry["model"].split(maxsplit=1)[0],
        "hardware_revision": recipe.get("hardware_revision"),
        "soc": recipe.get("soc"),
        "flash": {
            "type": flash_type,
            "capacity_bytes": recipe.get("flash_capacity_bytes"),
            "firmware_limit_bytes": limit,
        },
        "dts": recipe.get("dts"),
        "usb_ports": recipe.get("usb_ports"),
        "radio_2g": recipe.get("radio_2g"),
        "radio_5g": recipe.get("radio_5g"),
        "config": source["config"],
        "recipe": source["recipe"],
        "workflow": source["bundle"]["workflow"],
        "image": {
            "format": "trx",
            "artifact": source["bundle"]["artifact"],
        },
        "excluded_services": recipe.get("excluded", []),
        "hardware_evidence": recipe.get("evidence"),
    }
