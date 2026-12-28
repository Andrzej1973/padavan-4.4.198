#!/usr/bin/env python3
"""Reject personal workstation and checkout paths in changed Markdown."""
import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PATTERNS = (
    ("Windows user profile", re.compile(r"(?i)\b[A-Z]:[\\/](?:Users|Documents)[\\/][A-Z0-9._-]+(?:[\\/]|$)")),
    ("WSL path", re.compile(r"(?i)\\\\wsl(?:\.localhost|\$)\\[^\s`\"'<>]+")),
    ("WSL path", re.compile(r"(?i)(?<!:)//wsl(?:\.localhost|\$)/[^\s`\"'<>]+")),
    ("Unix home directory", re.compile(r"(?i)/home/[a-z][a-z0-9._-]*(?:/|$)")),
    ("Windows home mounted in Linux", re.compile(r"(?i)/mnt/[a-z]/Users/[a-z0-9._-]+(?:/|$)")),
    ("UNC share path", re.compile(r"(?i)\\\\[a-z0-9._-]+\\[a-z0-9_$ .-]+(?:\\[^\s]*)?")),
)


def find_local_path_categories(text):
    """Return line number and category without echoing the private path."""
    findings = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        for category, pattern in PATTERNS:
            if pattern.search(line):
                findings.append((line_number, category))
    return findings


def changed_markdown(base, head):
    result = subprocess.run(
        ["git", "-C", str(ROOT), "diff", "--name-only", "--diff-filter=ACMR", "-z", base, head],
        check=True,
        capture_output=True,
    )
    paths = (item.decode("utf-8") for item in result.stdout.split(b"\0") if item)
    return sorted(path for path in paths if path.lower().endswith(".md"))


def tracked_markdown():
    result = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "-z", "--", "*.md"],
        check=True,
        capture_output=True,
    )
    paths = (item.decode("utf-8") for item in result.stdout.split(b"\0") if item)
    return sorted(paths)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="Git revision before the change")
    parser.add_argument("--head", help="Git revision after the change")
    parser.add_argument("--all-tracked", action="store_true", help="scan every tracked Markdown file")
    args = parser.parse_args()
    if args.all_tracked:
        paths = tracked_markdown()
    elif args.base and args.head:
        paths = changed_markdown(args.base, args.head)
    else:
        parser.error("provide --base and --head, or use --all-tracked")

    errors = []
    for name in paths:
        path = ROOT / name
        if not path.is_file():
            continue
        for line_number, category in find_local_path_categories(path.read_text(encoding="utf-8")):
            errors.append(f"{name}:{line_number}: {category}")
    if errors:
        print("Public Markdown contains local workstation paths:", file=sys.stderr)
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"PASS: checked {len(paths)} Markdown file(s) for local workstation paths")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
