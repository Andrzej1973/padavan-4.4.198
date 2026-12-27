"""Adapt the active build registries to the Builder catalog."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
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
