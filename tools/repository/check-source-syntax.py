#!/usr/bin/env python3
"""Compile maintained Python sources and parse tracked shell scripts."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
tracked = subprocess.run(
    ["git", "-C", str(ROOT), "ls-files", "-z"],
    check=True, capture_output=True,
).stdout.split(b"\0")

python_roots = (
    "builder/", "tools/", ".internal/build-engine/", ".internal/tests/",
)
shell_roots = (
    "tools/", ".internal/build-engine/", ".internal/tests/",
    ".internal/firmware/overlay/padavan-4.4/",
)
python_files = []
shell_files = []
for raw in tracked:
    if not raw:
        continue
    name = raw.decode("utf-8")
    path = ROOT / name
    if not path.is_file():
        continue
    if name.endswith(".py") and name.startswith(python_roots):
        python_files.append((name, path))
    if name.endswith(".sh") and name.startswith(shell_roots):
        shell_files.append((name, path))

errors = []
for name, path in python_files:
    try:
        source = path.read_text(encoding="utf-8-sig")
        compile(source, name, "exec")
    except (OSError, UnicodeError, SyntaxError) as error:
        errors.append(f"Python syntax: {name}: {error}")

for name, path in shell_files:
    result = subprocess.run(["bash", "-n", str(path)], capture_output=True, text=True)
    if result.returncode:
        detail = (result.stderr or result.stdout).strip()
        errors.append(f"Shell syntax: {name}: {detail}")

if errors:
    print("\n".join(errors), file=sys.stderr)
    raise SystemExit(1)

print(f"PASS: Python syntax for {len(python_files)} tracked files")
print(f"PASS: Bash syntax for {len(shell_files)} tracked shell scripts")
