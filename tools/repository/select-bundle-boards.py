#!/usr/bin/env python3
"""Compatibility entry point for all-board rebuild and reuse planning."""
from pathlib import Path
import sys

ENGINE = Path(__file__).resolve().parents[2] / ".internal/build-engine/assemble"
sys.path.insert(0, str(ENGINE))
from select_bundle import main, next_build, recipient_matrix, release_numbers, select


if __name__ == "__main__":
    main()
