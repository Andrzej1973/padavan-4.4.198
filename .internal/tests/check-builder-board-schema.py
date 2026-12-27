#!/usr/bin/env python3
"""Check Builder board records against the public schema and recipe paths."""
from collections import Counter
import json
from pathlib import Path
import sys

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".internal/firmware/boards"))
from board_catalog import catalog, describe


def main():
    schema = json.loads((ROOT / "builder/schemas/board-v1.schema.json").read_text())
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema)
    entries = list(catalog())
    duplicates = [board_id for board_id, count in Counter(
        entry["id"] for entry in entries
    ).items() if count > 1]
    if duplicates:
        raise SystemExit(f"Duplicate Builder board IDs: {duplicates}")

    for entry in entries:
        record = describe(entry)
        for error in validator.iter_errors(record):
            raise SystemExit(f"{entry['id']} {error.json_path}: {error.message}")
        for field in ("config", "workflow"):
            if not (ROOT / record[field]).is_file():
                raise SystemExit(f"{entry['id']} references a missing {field}: {record[field]}")

    if not entries:
        raise SystemExit("Builder catalog is empty")
    record = describe(entries[0])
    for broken in (
        {**record, "profiles": []},
        {**record, "profiles": ["All"]},
        {**record, "flash": {**record["flash"], "firmware_limit_bytes": 0}},
    ):
        if validator.is_valid(broken):
            raise SystemExit("Builder schema accepted an invalid board record")

    print(f"PASS: {len(entries)} board records and three negative cases")


if __name__ == "__main__":
    main()
