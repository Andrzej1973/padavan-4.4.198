#!/usr/bin/env python3
"""Bind the imported WR1200JS WG2 implementation to an explicitly selected board."""

import argparse
import re
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("sdk", type=Path)
parser.add_argument("product")
parser.add_argument("board_macro")
args = parser.parse_args()
if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*", args.product)
        or not re.fullmatch(r"BOARD_[A-Za-z0-9_]+", args.board_macro)
        or args.product == "WR1200JS" or args.board_macro == "BOARD_WR1200JS"):
    parser.error("supply the target product ID and target C board macro")
board = args.sdk / "trunk/configs/boards" / args.product
if not re.search(r"(?<!\S)-D" + re.escape(args.board_macro) + r"(?!\S)", (board / "board.mk").read_text()):
    parser.error("the target board makefile does not define the requested macro")

user = args.sdk / "trunk/user"
guard = "defined(APP_AMNEZIAWG) && defined(BOARD_WR1200JS)"
guards = (
    ("rc/rc.c", 3),
    ("rc/firewall_ex.c", 9),
    ("shared/defaults.c", 1),
    ("httpd/web_ex.c", 1),
)
updates = {}
for name, count in guards:
    path = user / name
    text = path.read_text()
    if text.count(guard) != count:
        raise SystemExit(f"Unexpected WG2 board guards in {path}")
    updates[path] = text.replace(guard, guard.replace("BOARD_WR1200JS", args.board_macro))
web = user / "httpd/web_ex.c"
text = updates[web]
actions_guard = '#if defined(BOARD_WR1200JS)\n\telse if (!strcmp(value, " InitWG2Server "))'
if text.count(actions_guard) != 1:
    raise SystemExit("Unexpected WG2 HTTP action guard")
updates[web] = text.replace(actions_guard, actions_guard.replace("BOARD_WR1200JS", args.board_macro))
makefile = user / "amneziawg/Makefile"
rule = 'ifeq ($(subst ",,$(CONFIG_FIRMWARE_PRODUCT_ID)),WR1200JS)'
text = makefile.read_text()
if text.count(rule) != 1:
    raise SystemExit("Unexpected WG2 install rule")
updates[makefile] = text.replace(rule, rule.replace("WR1200JS", args.product))
for path, text in updates.items():
    path.write_text(text)
print(f"PASS WG2 target selectors: defaults, lifecycle, firewall, HTTP actions and installation for {args.product}")
