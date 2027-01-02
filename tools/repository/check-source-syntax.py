#!/usr/bin/env python3
"""Compile maintained Python sources, parse tracked shell scripts and check
that the repository scripts started by workflows exist and that every uploaded
artifact has a retention period."""
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
tracked = subprocess.run(
    ["git", "-C", str(ROOT), "ls-files", "-z"],
    check=True, capture_output=True,
).stdout.split(b"\0")

# .internal contains the maintained build engine, firmware overlays and tests.
python_roots = ("builder/", "tools/", ".internal/")
shell_roots = ("tools/", ".internal/")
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

# A manual workflow can keep a stale path for a long time before it runs.
SCRIPT_CALL = re.compile(
    r"\b(?:bash|python3)(?:\s+-[BI])*\s+((?:tools|builder|\.internal)/[\w./-]+\.(?:py|sh))\b")


def missing_scripts(text, known):
    return sorted(set(SCRIPT_CALL.findall(text)) - known)


assert missing_scripts("run: python3 -B tools/a.py && bash tools/b.sh x", {"tools/a.py"}) == ["tools/b.sh"]
def uploads_without_retention(text):
    """Return the line numbers of upload steps that fall back to the 90-day default."""
    lines = text.splitlines()
    found = []
    for number, line in enumerate(lines):
        if not re.match(r"\s*(?:- )?uses:\s*actions/upload-artifact@", line):
            continue
        start = number
        while not lines[start].lstrip().startswith("- "):
            start -= 1
        indent = len(lines[start]) - len(lines[start].lstrip())
        end = number + 1
        while end < len(lines) and (not lines[end].strip() or len(lines[end]) - len(lines[end].lstrip()) > indent):
            end += 1
        if not any(re.match(r"\s*retention-days:\s*\S", item) for item in lines[start:end]):
            found.append(number + 1)
    return found


UPLOAD = "  - name: a\n    uses: actions/upload-artifact@v7\n    with:\n      name: a\n"
assert uploads_without_retention(UPLOAD + "  - run: b\n") == [2]
assert uploads_without_retention(UPLOAD + "      retention-days: 3\n  - run: b\n") == []
assert uploads_without_retention(UPLOAD + "  - uses: actions/upload-artifact@v7\n    with:\n      retention-days: 3\n") == [2]
names = {raw.decode("utf-8") for raw in tracked if raw}
workflows = sorted(name for name in names if re.fullmatch(r"\.github/workflows/[^/]+\.yml", name))
for name in workflows:
    for script in missing_scripts((ROOT / name).read_text(encoding="utf-8"), names):
        errors.append(f"Workflow script: {name}: {script} is not tracked")
    for line in uploads_without_retention((ROOT / name).read_text(encoding="utf-8")):
        errors.append(f"Artifact retention: {name}:{line}: set retention-days")

if errors:
    print("\n".join(errors), file=sys.stderr)
    raise SystemExit(1)

print(f"PASS: Python syntax for {len(python_files)} tracked files")
print(f"PASS: Bash syntax for {len(shell_files)} tracked shell scripts")
print(f"PASS: script paths used by {len(workflows)} workflows exist")
print("PASS: every uploaded artifact has a retention period")
