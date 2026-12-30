#!/usr/bin/env python3
"""Check that board registry and documentation snapshots agree."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / ".internal/firmware/boards/boards.json"
ARCHITECTURE = ROOT / "docs/BOARD-PROFILE-ARCHITECTURE.md"
PROJECT_STATUS = ROOT / "docs/PROJECT-STATUS.md"
KERNEL_NOTES = ROOT / ".internal/firmware/overlay/padavan-4.4/ports/linux-4.4.302/README.md"
EXPECTED_KERNEL = "4.4.302"
STATUS_START = "<!-- BEGIN GENERATED BOARD REGISTRY SUMMARY -->"
STATUS_END = "<!-- END GENERATED BOARD REGISTRY SUMMARY -->"


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SystemExit(f"Cannot read {path.relative_to(ROOT)}: {exc}") from exc


def table_rows(text: str) -> list[list[str]]:
    rows = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|") or not stripped.endswith("|"):
            continue
        rows.append([cell.strip() for cell in stripped.strip("|").split("|")])
    return rows


def find_board_row(rows: list[list[str]], board_id: str) -> list[str] | None:
    marker = chr(96) + board_id + chr(96)
    matches = [row for row in rows if marker in row]
    if len(matches) > 1:
        raise SystemExit(f"Documentation contains duplicate rows for {board_id}")
    return matches[0] if matches else None


def render_project_status_summary(registry: dict) -> str:
    boards = registry.get("boards", [])
    development = registry.get("development_boards", [])
    enabled = sum(board.get("build_enabled") is True for board in boards)
    disabled = len(boards) - enabled
    return "\n".join([
        f"**Registry snapshot:** {len(boards)} registered; {enabled} build-enabled; "
        f"{disabled} not build-enabled; {len(development)} in development.",
        "",
        "Detailed models, profiles and exact status values are shown in the "
        "[Builder board table](../README.md). The machine-readable source is "
        "[boards.json](../.internal/firmware/boards/boards.json).",
    ])


def sync_project_status(registry: dict, write: bool) -> None:
    text = read(PROJECT_STATUS)
    if text.count(STATUS_START) != 1 or text.count(STATUS_END) != 1:
        raise SystemExit("PROJECT-STATUS.md must contain exactly one generated board summary block")
    start = text.index(STATUS_START)
    end = text.index(STATUS_END)
    if start >= end:
        raise SystemExit("PROJECT-STATUS.md has invalid generated board summary markers")
    current = text[start + len(STATUS_START):end].strip("\n")
    expected = render_project_status_summary(registry)
    if current == expected:
        return
    if not write:
        raise SystemExit(
            "PROJECT-STATUS.md board registry summary is stale; "
            "run python3 -B tools/repository/check-documentation-state.py --write"
        )
    updated = text[:start + len(STATUS_START)] + "\n" + expected + "\n" + text[end:]
    PROJECT_STATUS.write_text(updated, encoding="utf-8")
    print("UPDATED: docs/PROJECT-STATUS.md board registry summary")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--write",
        action="store_true",
        help="regenerate the board registry summary in docs/PROJECT-STATUS.md",
    )
    args = parser.parse_args()

    try:
        registry = json.loads(read(REGISTRY))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Invalid board registry JSON: {exc}") from exc

    boards = registry.get("boards")
    if not isinstance(boards, list):
        raise SystemExit("Board registry has no boards list")
    enabled = [board for board in boards if board.get("build_enabled") is True]
    if not enabled:
        raise SystemExit("Board registry has no build-enabled boards")

    # The current count/status snapshot in the project status document is
    # generated from this registry; the registry remains the source of truth.
    sync_project_status(registry, args.write)

    architecture_rows = table_rows(read(ARCHITECTURE))
    kernel_rows = table_rows(read(KERNEL_NOTES))

    ids = [board.get("id") for board in enabled]
    if any(not isinstance(board_id, str) or not board_id for board_id in ids):
        raise SystemExit("A build-enabled board has no valid ID")
    if len(set(ids)) != len(ids):
        raise SystemExit("Build-enabled board IDs are not unique")

    for board in enabled:
        board_id = board["id"]
        selected_kernel = board.get("linux", EXPECTED_KERNEL)
        if selected_kernel != EXPECTED_KERNEL:
            raise SystemExit(
                f"{board_id} selects {selected_kernel}, but the shared "
                f"documentation baseline is {EXPECTED_KERNEL}"
            )

        architecture_row = find_board_row(architecture_rows, board_id)
        if architecture_row is None:
            raise SystemExit(f"Board architecture table is missing {board_id}")
        if len(architecture_row) < 3 or architecture_row[2] != EXPECTED_KERNEL:
            raise SystemExit(f"Board architecture table has stale kernel for {board_id}")

        kernel_row = find_board_row(kernel_rows, board_id)
        if kernel_row is None:
            raise SystemExit(f"Kernel validation table is missing {board_id}")
        if kernel_row[-1] != EXPECTED_KERNEL:
            raise SystemExit(f"Kernel validation table has stale kernel for {board_id}")

    print(
        f"PASS: both documentation tables cover all {len(enabled)} "
        f"build-enabled IDs and select Linux {EXPECTED_KERNEL}"
    )
    print("PASS: PROJECT-STATUS registry summary matches boards.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
