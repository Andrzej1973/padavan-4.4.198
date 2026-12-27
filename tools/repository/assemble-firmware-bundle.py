#!/usr/bin/env python3
"""Compatibility entry point for the all-board bundle assembler."""
from pathlib import Path
import sys

ENGINE = Path(__file__).resolve().parents[2] / ".internal/build-engine/package"
sys.path.insert(0, str(ENGINE))
from assemble_bundle import main, verify_board_zip


if __name__ == "__main__":
    main()
