#!/usr/bin/env python3
"""Check that board registry and documentation snapshots agree."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / ".internal/firmware/boards/boards.json"
ARCHITECTURE = ROOT / "docs/BOARD-PROFILE-ARCHITECTURE.md"
KERNEL_NOTES = ROOT / ".internal/firmware/overlay/padavan-4.4/ports/linux-4.4.302/README.md"
EXPECTED_KERNEL = "4.4.302"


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
    marker = f"`{board_id}`"
    matches = [row for row in rows if marker in row]
    if len(matches) > 1:
        raise SystemExit(f"Documentation contains duplicate rows for {board_id}")
    return matches[0] if matches else None


def main() -> int:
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

    architecture_rows = table_rows(read(ARCHITECTURE))
    kernel_rows = table_rows(read(KERNEL_NOTES))

    ids = [board.get("id") for board in enabled]
    if any(not isinstance(board_id, str) or not board_id for board_id in ids):
        raise SystemExit("A build-enabled board has no valid ID")
    if len(set(ids)) != len(ids):
        raise SystemExit("Build-enabled board IDs are not unique")

    for board in enabled:
        board_id = board["id"]
        recipient = board.get("recipient") or {}
        selected_kernel = recipient.get("linux", EXPECTED_KERNEL)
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
