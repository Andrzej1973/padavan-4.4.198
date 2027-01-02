#!/usr/bin/env python3
"""Select build-enabled firmware platforms affected by a pull request.

The canonical board catalog's bundle.paths are the build-input contract.
Documentation and repository audit helpers do not trigger expensive builds.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASSEMBLE = ROOT / ".internal/build-engine/assemble"
sys.path.insert(0, str(ASSEMBLE))
from select_bundle import matches

sys.path.insert(0, str(ROOT / "tools/repository"))
from board_catalog import load

CATALOG = ".internal/firmware/boards/boards.json"
PACKAGE_COORDINATOR = ".github/workflows/router-firmware-bundle.yml"
ABI_CHECKS = "tools/abi-checks/"


def buildable(boards):
    return [entry for entry in boards if entry.get("build_enabled") and entry.get("bundle")]


def relevant_paths(changed_paths):
    """Exclude documentation and audit/coordinator-only changes."""
    result = set()
    for name in changed_paths:
        if name.startswith("docs/") or name.startswith("tools/repository/"):
            continue
        # Only the ABI workflow runs these; check-firmware-ci.py enforces it.
        if name.startswith(ABI_CHECKS):
            continue
        if name == PACKAGE_COORDINATOR:
            continue
        result.add(name)
    return sorted(result)


def select_affected(boards, changed_paths, all_boards=False):
    """Return board IDs in canonical catalogue order."""
    available = buildable(boards)
    if all_boards:
        return [entry["id"] for entry in available]

    changed = set(changed_paths)
    if CATALOG in changed:
        return [entry["id"] for entry in available]

    paths = relevant_paths(changed)
    if not paths:
        return []

    selected = []
    for entry in available:
        matched = matches(entry["bundle"]["paths"], paths)
        if matched:
            selected.append(entry["id"])
    return selected


def diff_paths(base, head):
    result = subprocess.run(
        ["git", "-C", str(ROOT), "diff", "--name-only", "--diff-filter=ACMRTD",
         f"{base}...{head}"],
        check=False, capture_output=True, text=True,
    )
    if result.returncode:
        raise SystemExit("Cannot determine changed firmware inputs: " + result.stderr.strip())
    return result.stdout.splitlines()


def emit_output(path, values):
    with path.open("a", encoding="utf-8") as stream:
        for key, value in values.items():
            stream.write(f"{key}={value}\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base")
    parser.add_argument("--head", required=True)
    parser.add_argument("--all", action="store_true", dest="all_boards")
    parser.add_argument("--github-output", type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()

    if args.all_boards:
        changed = []
    else:
        if not args.base:
            parser.error("--base is required unless --all is selected")
        changed = diff_paths(args.base, args.head)

    boards = load(ROOT)
    ids = select_affected(boards, changed, all_boards=args.all_boards)
    by_id = {entry["id"]: entry for entry in boards}
    wr1200js = "wr1200js" in ids
    recipients = [
        {"id": board_id, "product": by_id[board_id]["product"]}
        for board_id in ids if by_id[board_id]["recipe"] == "recipient"
    ]
    wr_profiles = (
        [{"profile": profile} for profile in ("standard", "sqm", "iot")]
        if wr1200js else []
    )
    values = {
        "wr1200js": "true" if wr1200js else "false",
        "wr_profiles": json.dumps(wr_profiles, separators=(",", ":")),
        "recipients": json.dumps(recipients, separators=(",", ":")),
        "selected_boards": json.dumps(ids, separators=(",", ":")),
    }
    report = {
        "source_sha": args.head,
        "mode": "all" if args.all_boards else "changed-platforms",
        "changed_paths": changed,
        "selected_boards": ids,
        "wr1200js_profiles": [item["profile"] for item in wr_profiles],
        "recipient_boards": recipients,
        "build_enabled_count": len(buildable(boards)),
    }
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if args.github_output:
        emit_output(args.github_output, values)

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as stream:
            stream.write("## Firmware platforms selected for compilation\n\n")
            stream.write(f"- Source SHA: `{args.head}`\n")
            stream.write(f"- Mode: `{report['mode']}`\n")
            stream.write(f"- Enabled platforms: {len(buildable(boards))}\n")
            stream.write(f"- Selected platforms: {len(ids)}\n")
            for board_id in ids:
                stream.write(f"  - `{board_id}`\n")
            if not ids:
                stream.write("- No firmware build inputs changed; fast CI remains required.\n")

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
