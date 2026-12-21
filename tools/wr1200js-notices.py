"""Known distribution notice sets for current and historical WR1200JS images."""
from pathlib import Path


def expected_notices(directory: Path):
    layouts = {
        "dropbear-2024.85-LICENSE": "546c17a865d9a0c309b7f0bc2b09d533e6943cd6f7b1d48ce9dc556e8b3233bf",
        "dropbear-2026.95-LICENSE": "499bf38d6885415d0559c6e36cb207d867d761765f4f9fb2ab0420113217bad4",
    }
    names = [name for name in layouts if (directory / name).is_file()]
    if len(names) != 1:
        raise SystemExit("Expected exactly one recognized WR1200JS Dropbear notice")
    name = names[0]
    return {
        name: "a99ce657d790b761c132ee7e0de18edb437ae6361e536d991c6a12f36e770445",
        "tcpdump-4.99.4-LICENSE": "8a54594d257e14a5260ac770f1633516cb51e3fc28c40136ce2697014eda7afd",
        "wr1200js-component-notices.txt": layouts[name],
    }
