#!/usr/bin/env python3
"""Check injection order, legacy exclusions, and SDK error propagation."""
import os
from pathlib import Path
import runpy
import subprocess
import tempfile

prepare = runpy.run_path(str(Path(__file__).with_name("prepare-legacy-vpn-kernel.py")))["prepare"]

with tempfile.TemporaryDirectory() as work:
    trunk = Path(work)
    kernel = trunk / "linux-4.4.x"
    kconfig = kernel / "net/netfilter/Kconfig"
    kconfig.parent.mkdir(parents=True)
    kconfig.write_text("config NF_CT_PROTO_GRE\n\ttristate\n")
    nat = kernel / "net/ipv4/netfilter/Kconfig"
    nat.parent.mkdir(parents=True)
    nat.write_text("config NF_NAT_PROTO_GRE\n\ttristate\n")
    donor = trunk / "configs/boards/WR1200JS/kernel-4.4.x.config"
    donor.parent.mkdir(parents=True)
    donor.write_text("CONFIG_PPPOE=y\n")
    configure = trunk / "configure"
    configure.write_text('cp -fL "$kernel_cf" "$kernel_tf"\necho configured\n')

    config_tool = kernel / "scripts/config"
    config_tool.parent.mkdir()
    config_tool.write_text(
        '#!/bin/sh\n'
        'test "$(cat "$2")" = CONFIG_PPPOE=y || exit 3\n'
        'printf "%s\n" "$@" > "$ARGS"\n'
        'exit "${CONFIG_TOOL_STATUS:-0}"\n'
    )
    config_tool.chmod(0o755)
    board_config = trunk / "board.config"
    board_config.write_text("CONFIG_PPPOE=y\n")
    effective = trunk / "effective.config"
    args = trunk / "args"

    env = {**os.environ, "ROOTDIR": work, "CONFIG_LINUXDIR": "linux-4.4.x",
           "kernel_cf": str(board_config), "kernel_tf": str(effective), "ARGS": str(args)}
    from unittest.mock import patch
    with patch.dict(os.environ, env):
        prepare(trunk)
    donor_args = args.read_text().splitlines()
    subprocess.run(["bash", str(configure)], env=env, check=True, capture_output=True)
    assert args.read_text().splitlines() == [
        "--file", str(effective), "--disable", "PPTP", "--disable", "PPPOL2TP",
        "--disable", "PPPOLAC", "--disable", "L2TP", "--disable", "L2TP_V3",
        "--disable", "NF_CONNTRACK_PPTP", "--disable", "NF_NAT_PPTP",
        "--disable", "NETFILTER_XT_MATCH_L2TP", "--module", "NF_CT_PROTO_GRE",
        "--module", "NF_NAT_PROTO_GRE",
    ]
    assert donor_args == ["--file", str(donor), *args.read_text().splitlines()[2:]]
    assert 'tristate "GRE connection tracking"' in kconfig.read_text()
    assert 'tristate "GRE NAT"' in nat.read_text()
    failed = subprocess.run(["bash", str(configure)], env={**env, "CONFIG_TOOL_STATUS": "2"},
                            capture_output=True)
    assert failed.returncode == 1 and not failed.stdout
    try:
        prepare(trunk)
    except SystemExit as error:
        assert "configuration copy changed" in str(error)
    else:
        raise AssertionError("Unexpected SDK input accepted")

print("PASS: Classic kernel policy applies after config copy and fails closed")
