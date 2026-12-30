#!/usr/bin/env python3
"""Resolve a manual Builder config against the selected commit's board registry."""

from __future__ import annotations

import argparse
import os
import re
import subprocess
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".internal/build-engine/configuration"))
from manual_config import board_entry, write_resolution


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--board", required=True, help="Builder board ID from boards.json")
    parser.add_argument("--profile", required=True, choices=("Standard", "SQM", "IoT", "Performance"))
    parser.add_argument("--config-overrides", default="", help="Optional custom config path under .internal/firmware/boards/custom/")
    parser.add_argument("--source-sha", default="", help="Exact source commit resolved by the build workflow")
    parser.add_argument("--base-config", type=Path, help="Override the registry config path for an internal recipe")
    parser.add_argument("--output-config", type=Path, required=True)
    parser.add_argument("--requested-config", type=Path, default=Path("firmware-requested.config"))
    parser.add_argument("--report", type=Path, default=Path("firmware-config-validation.json"))
    args = parser.parse_args()

    try:
        target = board_entry(ROOT, args.board)
        base = args.base_config or ROOT / target.get("profile_configs", {}).get(args.profile, target["config"])
        source_sha = args.source_sha or os.environ.get("CONFIG_SOURCE_SHA") or os.environ.get("GITHUB_SHA")
        if not source_sha:
            source_sha = subprocess.check_output(
                ["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True
            ).strip()
        if not re.fullmatch(r"[0-9a-f]{40}", source_sha):
            raise ValueError("Source revision must be the full 40-character Git SHA resolved by the build workflow")
        report = write_resolution(
            ROOT, target, args.profile, base, args.config_overrides or None,
            args.output_config if args.output_config.is_absolute() else ROOT / args.output_config,
            args.requested_config if args.requested_config.is_absolute() else ROOT / args.requested_config,
            args.report if args.report.is_absolute() else ROOT / args.report,
            source_sha,
        )
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error

    print(f"PASS manual config for {report['product']} ({report['profile']})")
    if report["override_file"]:
        print(f"Applied {len(report['overrides'])} selector override(s) from {report['override_file']['path']}")
    else:
        print("No custom override file supplied; using the selected maintained profile.")
    print(f"Requested config SHA-256: {report['requested_config_sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
