#!/usr/bin/env python3
"""Apply Classic VPN policy whenever the SDK copies a kernel configuration."""
import argparse
import subprocess
from pathlib import Path

DISABLED = (
    "PPTP", "PPPOL2TP", "PPPOLAC", "L2TP", "L2TP_V3",
    "NF_CONNTRACK_PPTP", "NF_NAT_PPTP", "NETFILTER_XT_MATCH_L2TP",
)


def prepare(trunk):
    configure = trunk / "configure"
    kernel = trunk / "linux-4.4.x"
    donor = trunk / "configs/boards/WR1200JS/kernel-4.4.x.config"
    copy = 'cp -fL "$kernel_cf" "$kernel_tf"\n'
    configure_text = configure.read_text()
    if configure_text.count(copy) != 1 or "# Classic legacy VPN policy" in configure_text:
        raise SystemExit("SDK kernel configuration copy changed")

    updated_kconfigs = {}
    for relative, symbol, label in (
        ("net/netfilter/Kconfig", "NF_CT_PROTO_GRE", "GRE connection tracking"),
        ("net/ipv4/netfilter/Kconfig", "NF_NAT_PROTO_GRE", "GRE NAT"),
    ):
        path = kernel / relative
        text = path.read_text()
        hidden = f"config {symbol}\n\ttristate\n"
        if text.count(hidden) != 1:
            raise SystemExit(f"SDK kernel configuration anchor changed for {symbol}")
        updated_kconfigs[path] = text.replace(hidden, f'config {symbol}\n\ttristate "{label}"\n')

    options = [argument for symbol in DISABLED for argument in ("--disable", symbol)]
    options += ["--module", "NF_CT_PROTO_GRE", "--module", "NF_NAT_PROTO_GRE"]
    # Recipient parity compares against the prepared donor template.
    subprocess.run([str(kernel / "scripts/config"), "--file", str(donor), *options], check=True)
    policy = (
        '# Classic legacy VPN policy\n'
        '"$ROOTDIR/$CONFIG_LINUXDIR/scripts/config" --file "$kernel_tf" '
        + " ".join(options) + " || exit 1\n"
    )
    configure.write_text(configure_text.replace(copy, copy + policy))
    for path, text in updated_kconfigs.items():
        path.write_text(text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trunk", type=Path)
    prepare(parser.parse_args().trunk)
