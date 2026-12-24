#!/usr/bin/env python3
"""Compare the effective kernel options of a recipient with the WR1200JS recipe."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bind import BOARD_WIRING, DONOR, PROFILE_OPTIONS, donor_only, options
from registry import board

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("tree", type=Path)
parser.add_argument("--board", required=True)
parser.add_argument("--profile", required=True)
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
target = board(args.board)
trunk = args.tree / "trunk"
expected = options((trunk / f"configs/boards/{DONOR}/kernel-4.4.x.config").read_text(encoding="utf-8"))
actual = options((trunk / "linux-4.4.x/.config").read_text(encoding="utf-8"))
exempt = set(target.get("kernel", {}))
missing = {}
for key, value in expected.items():
    if value not in ("y", "m") or key in exempt or key in PROFILE_OPTIONS or donor_only(key, target):
        continue
    if not target["usb_ports"] and key.startswith("CONFIG_USB"):
        continue
    if actual.get(key, "n") == "n":
        missing[key] = value
# Numbers and strings also decide behaviour, for example the station limit of the radios.
for key, value in expected.items():
    if value in ("y", "m", "n") or key in exempt or donor_only(key, target) or key.startswith(BOARD_WIRING):
        continue
    if actual.get(key) != value:
        missing[key] = f"{value}, not {actual.get(key)}"
differences = {key: value for key, value in missing.items() if not key.startswith(BOARD_WIRING)}
report = {"board": args.board, "profile": args.profile, "missing_services": differences,
          "hardware_differences": sorted(set(missing) - set(differences)), "success": not differences}
args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
device_tree = trunk / "linux-4.4.x/arch/mips/boot/dts/ralink" / (target["dts"] + ".dts")
if "vbus-supply" in device_tree.read_text(encoding="utf-8") and actual.get("CONFIG_REGULATOR_FIXED_VOLTAGE") != "y":
    raise SystemExit(f"{args.board} cannot switch USB power: CONFIG_REGULATOR_FIXED_VOLTAGE is off")
if differences:
    raise SystemExit(f"{args.board} lacks WR1200JS kernel options: " + ", ".join(sorted(differences)))
if (actual.get("CONFIG_NET_SCH_CAKE", "n") == "m") != (args.profile == "SQM"):
    raise SystemExit("CAKE selection does not match the profile")
print(f"PASS {args.board}: effective kernel options match the WR1200JS recipe")
