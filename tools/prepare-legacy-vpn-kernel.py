#!/usr/bin/env python3
"""Apply Classic VPN policy whenever the SDK copies a kernel configuration."""
import argparse
from pathlib import Path

DISABLED = (
    "PPTP", "PPPOL2TP", "PPPOLAC", "L2TP", "L2TP_V3",
    "NF_CONNTRACK_PPTP", "NF_NAT_PPTP", "NETFILTER_XT_MATCH_L2TP",
)


def prepare(trunk):
    configure = trunk / "configure"
    kconfig = trunk / "linux-4.4.x/net/netfilter/Kconfig"
    copy = 'cp -fL "$kernel_cf" "$kernel_tf"\n'
    hidden_gre = "config NF_CT_PROTO_GRE\n\ttristate\n"
    configure_text = configure.read_text()
    kconfig_text = kconfig.read_text()
    if configure_text.count(copy) != 1 or kconfig_text.count(hidden_gre) != 1:
        raise SystemExit("SDK kernel configuration anchors changed")
    policy = (
        '"$ROOTDIR/$CONFIG_LINUXDIR/scripts/config" --file "$kernel_tf" '
        + " ".join(f"--disable {symbol}" for symbol in DISABLED)
        + " --module NF_CT_PROTO_GRE || exit 1\n"
    )
    configure.write_text(configure_text.replace(copy, copy + policy))
    kconfig.write_text(kconfig_text.replace(
        hidden_gre, 'config NF_CT_PROTO_GRE\n\ttristate "GRE connection tracking"\n'
    ))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trunk", type=Path)
    prepare(parser.parse_args().trunk)
