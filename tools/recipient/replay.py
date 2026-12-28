#!/usr/bin/env python3
"""Compatibility entry point for the Builder recipient recipe."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / ".internal/build-engine/prepare"))
from recipient_recipe import main

if __name__ == "__main__":
    main()
