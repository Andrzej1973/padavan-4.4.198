"""Known distribution notice sets for current and historical WR1200JS images."""
from pathlib import Path


def expected_notices(directory: Path):
    layouts = {
        ('2024.85', '4.99.4'): "546c17a865d9a0c309b7f0bc2b09d533e6943cd6f7b1d48ce9dc556e8b3233bf",
        ('2024.85', '4.99.7'): "ffec113e1f757bfce86a843293c6ab8ef9f92aff6254367987f05301504cfcd7",
        ('2026.95', '4.99.4'): "499bf38d6885415d0559c6e36cb207d867d761765f4f9fb2ab0420113217bad4",
        ('2026.95', '4.99.7'): "3b81c2fe8bc6aacdf26d5cb8488cb705ba21a168d5554db3a7c50224f890fc1e",
    }
    dropbear = [v for v in ("2024.85", "2026.95") if (directory / f"dropbear-{v}-LICENSE").is_file()]
    tcpdump = [v for v in ("4.99.4", "4.99.7") if (directory / f"tcpdump-{v}-LICENSE").is_file()]
    if len(dropbear) != 1 or len(tcpdump) != 1:
        raise SystemExit("Expected one recognized Dropbear and tcpdump notice each")
    return {
        f"dropbear-{dropbear[0]}-LICENSE": "a99ce657d790b761c132ee7e0de18edb437ae6361e536d991c6a12f36e770445",
        f"tcpdump-{tcpdump[0]}-LICENSE": "8a54594d257e14a5260ac770f1633516cb51e3fc28c40136ce2697014eda7afd",
        "wr1200js-component-notices.txt": layouts[dropbear[0], tcpdump[0]],
    }
