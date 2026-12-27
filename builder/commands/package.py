#!/usr/bin/env python3
"""Package the verified profiles selected in Padavan Classic Builder."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "builder/cli"))
sys.path.insert(0, str(ROOT / ".internal/build-engine/package"))
from catalog import catalog, select
from verified_profiles import package


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("staging", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("model")
    parser.add_argument("profile")
    parser.add_argument("revision")
    args = parser.parse_args()
    package(args.staging, args.output, select(catalog(), args.model, args.profile), args.revision)


if __name__ == "__main__":
    main()
