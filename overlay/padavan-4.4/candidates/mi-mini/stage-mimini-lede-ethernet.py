#!/usr/bin/env python3
"""Reconstruct the pinned LEDE Ethernet sources in a new staging directory."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import time
from urllib.request import urlopen


def download(url):
    for delay in (5, 15, 45, 0):
        try:
            with urlopen(url, timeout=30) as response:
                return response.read()
        except OSError as error:
            if not delay:
                raise
            print(f"{url}: {error}; next attempt in {delay} s")
            time.sleep(delay)


def stage(destination):
    revision = "14fb5b4f15c2ea1d3e3912add38a4036088b93fa"
    base = f"https://raw.githubusercontent.com/openwrt/openwrt/{revision}/target/linux/ramips/patches-4.4"
    manifest = Path(__file__).with_name("mt7620-lede-ethernet.sha256")
    patches = []
    for line in manifest.read_text().splitlines():
        digest, name = line.split()
        patch = download(f"{base}/{name}")
        if hashlib.sha256(patch).hexdigest() != digest:
            raise ValueError(f"LEDE patch digest mismatch: {name}")
        patches.append(patch)

    destination = destination.resolve()
    destination.mkdir()
    source = destination / "src"
    source.mkdir()
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(destination))
    for patch in patches:
        subprocess.run(
            ["git", "apply", "--include=drivers/net/ethernet/mediatek/*"],
            input=patch, cwd=source, env=env, check=True,
        )
    timeout_patch = Path(__file__).with_name("mt7620-vlan-timeout.patch").resolve()
    subprocess.run(["git", "apply", str(timeout_patch)], cwd=source, env=env, check=True)

    factory_patch = Path(__file__).with_name("mt7620-r1cm-factory-mac.patch").resolve()
    subprocess.run(["git", "apply", str(factory_patch)], cwd=source, env=env, check=True)

    portmap_patch = Path(__file__).with_name("mt7620-r1cm-portmap.patch").resolve()
    subprocess.run(["git", "apply", str(portmap_patch)], cwd=source, env=env, check=True)

    driver = source / "drivers/net/ethernet/mediatek"
    for name in ("Kconfig", "Makefile", "mtk_eth_soc.c", "gsw_mt7620.c", "soc_mt7620.c"):
        if not (driver / name).is_file():
            raise ValueError(f"Missing staged Ethernet source: {name}")
    print(driver)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    stage(parser.parse_args().destination)
