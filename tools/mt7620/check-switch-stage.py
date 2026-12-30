#!/usr/bin/env python3
"""Run mimini-switch-stage --set against a simulated swconfig, for every change of the WAN socket."""
import itertools
import os
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PORT = ROOT / ".internal/firmware/overlay/padavan-4.4/candidates/mi-mini"
# Staged values become readable only after "set apply", as in the switch driver.
SWCONFIG = '''#!/bin/sh
state=${0%/*}/state
case "$*" in
  "dev mt7620 set apply") [ ! -e "$state/broken" ] || exit 1; for f in "$state"/staged/*; do [ -e "$f" ] && mv "$f" "$state/applied/"; done; exit 0 ;;
esac
shift 2
case "$1" in
  vlan|port) key="$1-$2-$4"; action=$3; shift 4 ;;
  *) key="global-$2"; action=$1; shift 2 ;;
esac
if [ "$action" = set ]; then printf '%s ' "$1" > "$state/staged/$key"; else cat "$state/applied/$key"; fi
'''


def check(sockets):
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        for folder in ("state/staged", "state/applied"):
            (work / folder).mkdir(parents=True)
        subprocess.run(["gcc", "-std=gnu99", "-Wall", "-Wextra", "-Werror", f"-DSOCKET_PORTS={sockets}", str(PORT / "mimini-switch-plan.c"),
                        "-o", str(work / "mimini-switch-plan")], check=True)
        source = (PORT / "mimini-switch-stage").read_text(encoding="utf-8")
        for old, new in (("/usr/bin/", f"{work}/"), ("/var/run/", f"{work}/")):
            assert old in source
            source = source.replace(old, new)
        for name, text in (("mimini-switch-stage", source), ("swconfig", SWCONFIG)):
            (work / name).write_text(text, encoding="utf-8", newline="\n")
            (work / name).chmod(0o755)
        env = {**os.environ, "PATH": f"{work}:{os.environ['PATH']}"}

        def run(*arguments):
            return subprocess.run([str(work / "mimini-switch-stage"), *arguments], env=env,
                                  capture_output=True, text=True).returncode

        modes = (*(str(socket) for socket in range(sockets.count(",") + 1)), "repeater")
        assert run("0") == 0 and subprocess.run(["swconfig", "dev", "mt7620", "set", "apply"], env=env).returncode == 0
        for old, new in itertools.product(modes, modes):
            assert run("--set", old) == 0 and run("--verify", old) == 0, (old, new)
            assert run("--set", new) == 0 and run("--verify", new) == 0, (old, new)
            assert not any(run("--verify", other) == 0 for other in modes if other != new), (old, new)
        assert run("--set", str(len(modes) - 1)) != 0, "a socket that the board does not have"
        (work / "state/applied/vlan-1-ports").write_text("9 ")
        assert run("--change", "0", "1") != 0, "a change from a topology that is not applied"
        assert run("--set", "0") == 0 and run("--verify", "0") == 0, "an unknown topology was not replaced"
        (work / "state/broken").touch()
        assert run("--set", "1") != 0, "a failed change was reported as applied"


def main():
    # Socket orders of the registered boards. Threads would share the files that are being written, so a start could fail
    # with "Text file busy".
    with ProcessPoolExecutor() as pool:
        list(pool.map(check, ("4,1,0", "0,4,1", "1,4,2", "0,1,2,3,4")))
    print("PASS the switch script moves the WAN socket between all modes")


if __name__ == "__main__":
    main()
