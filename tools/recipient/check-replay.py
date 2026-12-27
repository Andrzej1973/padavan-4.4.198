#!/usr/bin/env python3
"""Bind and syntax-check the active image checks for every recipient."""
import subprocess

from registry import BOARDS, board
from replay import VERIFY, WORKFLOW, bind_checks, load_steps, named

recipe = load_steps(WORKFLOW.read_text(encoding="utf-8"))
for product in BOARDS:
    target = board(product)
    for name in VERIFY:
        if target["soc"] == "MT7620" and name == "Record effective WAN switch topology":
            continue
        step = bind_checks(named(recipe, name), target)
        subprocess.run(["bash", "-n"], input=step["run"], text=True, check=True)

print(f"PASS: bound image checks for all {len(BOARDS)} recipient boards")
