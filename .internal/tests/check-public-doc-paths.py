#!/usr/bin/env python3
"""Exercise the local-workspace path detector used by Repository checks."""
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
findings = runpy.run_path(str(ROOT / "tools/repository/check-public-doc-paths.py"))[
    "find_local_path_categories"
]

safe_examples = (
    "Use docs/BUILD-SYSTEM.md from the repository root.",
    r"Example only: C:\path\to\staged-source.",
    "See https://example.com/docs for upstream references.",
)
for example in safe_examples:
    if findings(example):
        raise SystemExit("Accepted relative/generalized text was classified as a local path")

private_examples = (
    r"C:\Users\example-user\Desktop\project\README.md",
    r"C:/Users/example-user/AppData/Local/Temp/build/",
    r"\\wsl.localhost\Ubuntu-22.04\home\example-user\project",
    "//wsl.localhost/Ubuntu-22.04/home/example-user/project",
    "/home/example-user/padavan-build/router-guide-work/README.md",
    r"\\build-server\Users\someone\project\README.md",
    "/mnt/c/Users/example-user/Documents/project/README.md",
)
for example in private_examples:
    if not findings(example):
        raise SystemExit("Failed to detect a local workstation path")

print("PASS: relative and generic examples allowed, six local path forms rejected")
