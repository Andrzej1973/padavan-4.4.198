"""Project the canonical board descriptions into the versioned Builder API."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def read_registry():
    return json.loads(
        (ROOT / ".internal/firmware/boards/boards.json").read_text(encoding="utf-8")
    )


def catalog():
    """Return Builder-selectable boards using fields from their canonical records."""
    for board in read_registry()["boards"]:
        if not board["build_enabled"]:
            continue
        yield {
            "id": board["id"],
            "model": board["name"],
            "product": board["product"],
            "platform": board["platform"],
            "profiles": list(board["profiles"]),
            "kernel": board["linux"],
            "status": board["status"],
            "config": board["config"],
            "profile_evidence": board.get("profile_evidence"),
            "release_tag_prefix": board["bundle"]["release_tag_prefix"],
            "image_format": "tplink-v3" if board["hardware"].get("image_format") == "tplink-v3" else "trx",
            **({"recovery": "tp_recovery.bin"} if board["hardware"].get("image_format") == "tplink-v3" else {}),
        }


def describe(entry):
    """Report one board's hardware and image metadata without changing recipe inputs."""
    source = next(
        board for board in read_registry()["boards"] if board["id"] == entry["id"]
    )
    hardware = source["hardware"]
    firmware_limit = int(hardware["firmware_limit"], 16)
    flash_type = hardware.get("flash_type")
    if flash_type is None and hardware.get("nand") is True:
        flash_type = "nand"
    return {
        **{key: value for key, value in entry.items()
           if key not in {"profile_evidence", "image_format", "recovery"}},
        "schema_version": 1,
        "manufacturer": entry["model"].split(maxsplit=1)[0],
        "hardware_revision": hardware.get("hardware_revision"),
        "soc": hardware.get("soc") or source["platform"],
        "flash": {
            "type": flash_type,
            "capacity_bytes": hardware.get("flash_capacity_bytes"),
            "firmware_limit_bytes": firmware_limit,
        },
        "dts": hardware.get("dts"),
        "usb_ports": hardware.get("usb_ports"),
        "radio_2g": hardware.get("radio_2g"),
        "radio_5g": hardware.get("radio_5g"),
        "config": source["config"],
        "recipe": source["recipe"],
        "workflow": source["bundle"]["workflow"],
        "image": {
            "format": entry.get("image_format", "trx"),
            "artifact": source["bundle"]["artifact"],
            **({"recovery": entry["recovery"]} if entry.get("recovery") else {}),
        },
        "excluded_services": source.get("excluded", []),
        "hardware_evidence": hardware.get("evidence"),
    }
