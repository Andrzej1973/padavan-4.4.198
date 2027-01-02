#!/usr/bin/env python3
"""Validate the exact owner-only ChatGPT command and enumerate buildable boards."""
from __future__ import annotations

import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
COMMAND = re.compile(r"/padavan-build-all CONFIRM ([0-9a-f]{40})")


def parse_confirmation(body: str) -> str:
    """Return the exact SHA confirmed by the owner; reject prose or extra commands."""
    match = COMMAND.fullmatch(body.strip())
    if not match:
        raise ValueError(
            "Expected exactly: /padavan-build-all CONFIRM <40-character lowercase main SHA>"
        )
    return match.group(1)


def enabled_board_ids() -> list[str]:
    sys.path.insert(0, str(ROOT / ".internal/firmware/boards"))
    from board_catalog import catalog

    entries = list(catalog())
    if not entries:
        raise ValueError("The canonical Builder catalog contains no build-enabled boards.")

    ids: list[str] = []
    for entry in entries:
        board_id = entry["id"]
        # The public Builder validator is the authority for whether All is accepted.
        subprocess.run(
            [sys.executable, "-B", "builder/cli/catalog.py", "validate", board_id, "All"],
            cwd=ROOT,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        ids.append(board_id)
    return ids


def prepare() -> None:
    expected_sha = parse_confirmation(os.environ["COMMENT_BODY"])
    current_sha = os.environ["CURRENT_SHA"].strip()
    checked_out_sha = os.environ["CHECKED_OUT_SHA"].strip()
    if current_sha != checked_out_sha:
        raise ValueError(
            f"Default branch moved after this controller run checked out {checked_out_sha}; current head is {current_sha}."
        )
    if expected_sha != current_sha:
        raise ValueError(
            f"Confirmed SHA {expected_sha} is not the current default-branch SHA {current_sha}."
        )

    board_ids = enabled_board_ids()
    (ROOT / "models-to-build.txt").write_text("\n".join(board_ids) + "\n", encoding="utf-8")
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
        output.write(f"expected_sha={expected_sha}\n")
        output.write(f"board_count={len(board_ids)}\n")
    print(f"Validated {len(board_ids)} build-enabled boards at {expected_sha}; profile=All.")


if __name__ == "__main__":
    try:
        if len(sys.argv) != 2 or sys.argv[1] != "prepare":
            raise ValueError("Usage: chatgpt_build_control.py prepare")
        prepare()
    except (KeyError, OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Build-control validation failed: {error}", file=sys.stderr)
        raise SystemExit(1)
