#!/usr/bin/env python3
"""Verify custom Builder selector values survive Kconfig normalization."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".internal/build-engine/configuration"))
from manual_config import verify_override_propagation


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--board", required=True, help="Firmware product ID")
    parser.add_argument("--requested", type=Path, default=Path("firmware-requested.config"))
    parser.add_argument("--effective", type=Path, required=True)
    parser.add_argument("--report", type=Path, default=Path("firmware-config-validation.json"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = verify_override_propagation(args.report, args.requested, args.effective, args.board)
    result["scope"] = "requested service-selector propagation through Kconfig; final ROMFS service/image gates are reported separately"
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"PASS manual config propagated to effective image config ({len(result['overrides'])} override(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
