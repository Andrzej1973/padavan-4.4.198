#!/usr/bin/env python3
"""Exercise wg2 shell lifecycle with isolated command and sysfs fixtures."""
import argparse
import fcntl
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

repository = Path(__file__).resolve().parent.parent
source = repository / ".internal/firmware/overlay/padavan-4.4/trunk/user/amneziawg/wg2-server.sh"

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--target-root", type=Path,
                    help="Run the packaged script using BusyBox ash from this WR1200JS ROMFS")
args = parser.parse_args()
shell = ["sh"]
if args.target_root:
    romfs = args.target_root.resolve()
    busybox = romfs / "bin/busybox"
    qemu = shutil.which("qemu-mipsel-static") or shutil.which("qemu-mipsel")
    if not qemu or not busybox.is_file():
        parser.error("--target-root requires MIPS BusyBox and qemu-mipsel")
    shell = [qemu, "-L", str(romfs), str(busybox), "sh"]
    source = romfs / "usr/bin/wg2-server.sh"
    if not source.is_file() or source.is_symlink() or not os.access(source, os.X_OK):
        parser.error("--target-root requires an executable packaged wg2-server.sh")



with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    config = root / "wg2.conf"
    config.write_text("[Interface]\nListenPort=51821\n")
    script = root / "server"
    script.write_text(
        source.read_text().replace("/sys/class/net", directory)
        .replace("/etc/storage", directory).replace("/var/run", directory)
        .replace("/usr/bin/wg-standard", "wg-standard")
    )
    mocks = {
        "stat": "echo 600:0",
        "nvram": 'case "$*" in "get wan_nat_x") printf "%s\n" "${WG2_NAT:-1}";; "get vpns_wg_port") printf "%s\n" "$WG1_PORT";; "get wg2_router_dns") echo "${WG2_ROUTER_DNS:-0}";; "get wg2_access") printf "%s\n" "${WG2_ACCESS:-internet}";; "get wg2_port") printf "%s\n" "${WG2_PORT:-}";; "get sshd_enable") printf "%s\n" "${WG2_SSHD:-2}";; "get http_proto") printf "%s\n" "${WG2_HTTP_PROTO:-0}";; "get http_lanport") printf "%s\n" "${WG2_HTTP_PORT:-8080}";; "get https_lport") printf "%s\n" "${WG2_HTTPS_PORT:-8443}";; "get wg2_mtu") printf "%s\n" "${WG2_MTU:-}";; esac',
        "iptables-restore": '''
[ "$*" = "-n" ] && cat > "$ROOT/firewall" || exit 1
if [ "$CHECK_REFRESH_LOCK" = 1 ]; then
    result=0
    sh "$ROOT/server" status 9>&- || result=$?
    [ "$result" = 3 ] || exit 1
    echo held > "$ROOT/firewall-lock"
fi
[ "$FAIL_FIREWALL" != 1 ]
''',
        "netstat": 'printf "%s\n" "$SOCKETS"',
        "wg-standard": 'echo "$*" >> "$ROOT/log"; if [ "$1" = genkey ]; then printf "%s=\n" "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"; exit 0; fi; if [ "$1" = pubkey ]; then read -r key; [ "$key" = "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=" ] || exit 1; printf "%s=\n" "BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB"; exit 0; fi; if [ "$1" = setconf ] && [ "$FAIL_REFRESH_READ" = 1 ]; then : > "$ROOT/refresh-read"; fi; case "$3" in listen-port) if [ "$FAIL_REFRESH_READ" = 1 ] && [ -f "$ROOT/refresh-read" ]; then if [ "$(cat "$ROOT/refresh-read")" = seen ]; then exit 1; fi; echo seen > "$ROOT/refresh-read"; fi; echo "$PORT";; latest-handshakes) printf "%s\n" "$HANDSHAKES";; esac',
        "ip": """
echo "$*" >> "$ROOT/log"
case "$1 $2" in
    'link add') mkdir "$ROOT/wg2";;
    'link del') [ "$KEEP_INTERFACE" != 1 ] || exit 0; [ "$FAIL_DELETE" != 1 ] || exit 1; rm -f "$ROOT/wg2/ifalias" "$ROOT/wg2/flags" "$ROOT/wg2/address"; rmdir "$ROOT/wg2";;
    'link set')
        case "$5" in
            alias) echo "$6" > "$ROOT/wg2/ifalias";;
            up) echo 0x1 > "$ROOT/wg2/flags";;
        esac;;
    '-o -4') [ "$HIDE_ADDRESS" != 1 ] && [ "$3 $4" = 'addr show' ] && [ "$5" = dev ] && cat "$ROOT/wg2/address"; exit 0;;
    '-4 addr') printf '1: wg2 inet %s\n' "$4" > "$ROOT/wg2/address";;
    '-4 route') printf '%s\n' "$ROUTES";;
esac
""",
    }
    mocks["nvram"] = """
if [ "$WG2_TRANSACTION" = 1 ]; then
    case "$1" in
        get) if [ -f "$ROOT/nvram-$2" ]; then cat "$ROOT/nvram-$2"; fi; exit 0;;
        set-checked) printf '%s' "${2#*=}" > "$ROOT/nvram-${2%%=*}"; exit $?;;
        commit-checked)
            if [ "$TX_FAILURE" = commit ] && [ ! -e "$ROOT/failed" ]; then
                : > "$ROOT/failed"
                exit 1
            fi
            : > "$ROOT/committed"
            exit 0;;
    esac
fi
""" + mocks["nvram"]
    mocks["wg-standard"] = """
if [ "$WG2_TRANSACTION" = 1 ] && [ "$*" = "show wg2 listen-port" ]; then
    value=$(cat "$ROOT/nvram-wg2_port")
    printf '%s\\n' "${value:-51821}"
    exit 0
fi
""" + mocks["wg-standard"]
    mocks["ip"] = """
if [ "$WG2_TRANSACTION" = 1 ] && [ "$*" = "link set dev wg2 mtu 1300" ] &&
   [ "$TX_FAILURE" = start ]; then exit 1; fi
""" + mocks["ip"]
    mocks["iptables-restore"] += """
result=$?
if [ "$WG2_TRANSACTION" = 1 ] && [ "$TX_FAILURE" = firewall ]; then
    if [ ! -e "$ROOT/failed" ]; then
        : > "$ROOT/failed"
        exit 1
    fi
fi
if [ "$WG2_TRANSACTION" = 1 ] && [ "$TX_FAILURE" = restore ]; then exit 1; fi
exit "$result"
"""
    for name, body in mocks.items():
        executable = root / name
        executable.write_text("#!/bin/sh\n" + body + "\n")
        executable.chmod(0o700)

    env = dict(os.environ, PATH=directory + ":" + os.environ["PATH"],
               ROOT=directory, PORT="51821", SOCKETS="", ROUTES="")

    def run(*args, expected=0, **overrides):
        result = subprocess.run([*shell, script, *args], env=dict(env, **overrides),
                                capture_output=True, text=True, timeout=5)
        assert result.returncode == expected, (args, result)
        return result

    with (root / "wg2-server.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run("status", expected=3)
        run("start", "192.168.31.1/24", expected=3)
        assert not (root / "log").exists()

    run("init", "51821", expected=1)
    original_config = config.read_text()
    config.unlink()
    run("init", "0", expected=2)
    run("init", "51820", expected=1)
    run("init", "51821", SOCKETS="udp 0 0 0.0.0.0:51821 0.0.0.0:*", expected=1)
    assert not config.exists()
    run("init", "51821")
    assert config.stat().st_mode & 0o777 == 0o600
    assert "PrivateKey=" in config.read_text()
    assert run("public-key").stdout == "B" * 43 + "=\n"
    configured = config.read_text()
    config.write_text(configured + "PrivateKey=duplicate\n")
    assert not run("public-key", expected=1).stdout
    config.write_text(configured)
    assert "A" * 43 not in (root / "log").read_text()
    run("init", "51822", expected=1)
    assert "ListenPort=51821" in config.read_text()
    peer_key = "C" * 43 + "="
    run("add-peer", "192.168.31.1/24", "192.168.32.2", peer_key, expected=1)
    run("add-peer", "192.168.31.1/24", "192.168.31.1", peer_key, expected=1)
    run("add-peer", "192.168.31.1/24", "192.168.31.2", peer_key)
    peer_config = config.read_text()
    info = run("peer-export-info", "192.168.31.1/24", peer_key)
    assert info.stdout == "192.168.31.2/32\t" + "B" * 43 + "=\t51821\t192.168.31.1/32\n"
    assert not run("peer-export-info", "192.168.31.1/24", "E" * 43 + "=", expected=1).stdout
    run("validate", "192.168.31.1/24")
    run("validate", "192.168.32.1/24", expected=1)
    run("start", "192.168.32.1/24", expected=1)
    assert not (root / "wg2").exists()

    assert run("list-peers").stdout == f"192.168.31.2/32\t{peer_key}\n"
    config.write_text(peer_config + "\n[Peer]\nAllowedIPs=192.168.31.3/32\n")
    assert not run("list-peers", expected=1).stdout
    config.write_text(peer_config)
    assert f"PublicKey={peer_key}\nAllowedIPs=192.168.31.2/32" in peer_config
    run("add-peer", "192.168.31.1/24", "192.168.31.3", peer_key, expected=1)
    run("add-peer", "192.168.31.1/24", "192.168.31.2", "D" * 43 + "=", expected=1)
    assert config.read_text() == peer_config
    other_key = "D" * 43 + "="
    run("add-peer", "192.168.31.1/24", "192.168.31.3", other_key)
    assert run("list-peer-accounts").stdout == run("list-peers").stdout
    before_edit = config.read_bytes()
    run("edit-peer", "192.168.31.1/24", "192.168.31.3", peer_key, "Gist", peer_key, expected=1)
    assert config.read_bytes() == before_edit
    run("edit-peer", "192.168.31.1/24", "192.168.31.2", peer_key, "Gist", peer_key)
    assert run("list-peer-accounts").stdout.splitlines()[0] == f"192.168.31.2/32\t{peer_key}\tGist"
    assert run("list-peers").stdout.splitlines()[0] == f"192.168.31.2/32\t{peer_key}"
    before_remove = config.read_bytes()
    run("remove-peer", "E" * 43 + "=", expected=1)
    assert config.read_bytes() == before_remove
    run("remove-peer", peer_key)
    managed_public = "B" * 43 + "="
    managed_private = "A" * 43 + "="
    run("generate-peer", "192.168.31.1/24", "192.168.31.2", "", "Managed")
    assert managed_private not in run("list-peer-accounts").stdout
    assert run("peer-export-key", managed_public).stdout.strip() == managed_private
    run("edit-peer", "192.168.31.1/24", "192.168.31.2", managed_public, "Renamed", managed_public)
    assert run("peer-export-key", managed_public).stdout.strip() == managed_private
    run("remove-peer", managed_public)
    assert not run("peer-export-key", managed_public, expected=1).stdout
    assert run("list-peers").stdout == f"192.168.31.3/32\t{other_key}\n"
    assert config.stat().st_mode & 0o777 == 0o600

    config.write_text(original_config)

    addr = "192.168.31.1/24"
    interface = root / "wg2"
    run("start", "192.168.31.999/24", expected=2)
    run("validate", addr, WG1_PORT="51821", expected=1)
    run("validate", addr, WG1_PORT="00051821", expected=1)
    run("validate", addr, WG1_PORT="00051820")
    run("start", addr, WG1_PORT="51821", expected=1)
    run("start", addr, expected=1, ROUTES="192.168.30.0/23 dev wg1 table 120")
    assert "-4 route show table all" in (root / "log").read_text().splitlines()
    assert "link add dev wg2 type wireguard" not in (root / "log").read_text().splitlines()
    run("start", addr, expected=1, ROUTES="local 192.168.31.3 dev wg1 table local")
    run("start", addr, expected=1, SOCKETS="udp 0 0 0.0.0.0:51821 0.0.0.0:*")
    assert not interface.exists()
    run("start", addr, expected=1, PORT="51822")
    assert not interface.exists()
    run("start", addr, expected=1, HIDE_ADDRESS="1")
    assert not interface.exists()
    run("start", addr)
    run("start", addr, expected=1)
    run("status")
    log = (root / "log").read_text().splitlines()
    run("validate", addr)
    run("validate", addr, ROUTES="192.168.31.0/24 dev wg2 proto kernel")
    run("validate", addr, expected=1,
        ROUTES="192.168.31.0/24 dev wg2 proto kernel\n192.168.31.3 dev wg1 table 120")
    run("validate", "192.168.31.999/24", expected=2)
    socket = "udp 0 0 0.0.0.0:51821 0.0.0.0:*"
    run("validate", addr, SOCKETS=socket)
    run("validate", addr, PORT="51822", SOCKETS=socket, expected=1)
    original_config = config.read_text()
    for port in ("0", "65536", "51821\nListenPort=51822"):
        config.write_text(f"[Interface]\nListenPort={port}\n")
        run("validate", addr, expected=1)
    config.unlink()
    run("validate", addr, expected=1)
    config.write_text(original_config)
    queries = (root / "log").read_text().splitlines()[len(log):]
    assert set(queries) == {"-o -4 addr show", "-4 route show table all", "show wg2 listen-port"}
    run("status")
    assert run("listen-port").stdout == "51821\n"
    with (root / "wg2-server.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        probe = subprocess.Popen([*shell, script, "listen-port"], env=env,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            probe.communicate(timeout=0.2)
        except subprocess.TimeoutExpired:
            pass
        else:
            raise AssertionError("Firewall probe returned while the lifecycle lock was held")
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)
        assert probe.communicate(timeout=5) == ("51821\n", "")
        assert probe.returncode == 0
    run("refresh-firewall")
    assert (root / "firewall").read_text().splitlines() == [
        "*nat", "-F WR_WG2_DMZ", "-F WR_WG2_SNAT", "-A WR_WG2_DMZ -p udp --dport 51821 -j ACCEPT",
        "-A WR_WG2_SNAT -s 192.168.31.1/24 -j MASQUERADE",
        "COMMIT", "*filter", "-F WR_WG2_INPUT", "-F WR_WG2_FORWARD", "-F WR_WG2_LAN",
        "-A WR_WG2_INPUT -p udp --dport 51821 -j ACCEPT",
        "-A WR_WG2_INPUT -i wg2 -p icmp --icmp-type echo-request -j ACCEPT",
        "-A WR_WG2_FORWARD -i wg2 -m conntrack --ctstate NEW -j ACCEPT", "-A WR_WG2_LAN -j DROP", "COMMIT",
    ]
    run("refresh-firewall", WG2_ACCESS="full")
    rules = (root / "firewall").read_text().splitlines()
    dns_rules = {f"-A WR_WG2_INPUT -i wg2 -d 192.168.31.1/32 -p {proto} --dport 53 -j ACCEPT"
                 for proto in ("udp", "tcp")}
    assert not dns_rules.intersection(rules)
    run("refresh-firewall", WG2_ROUTER_DNS="1")
    assert dns_rules.issubset((root / "firewall").read_text().splitlines())
    assert set(run("dns-firewall-rules", WG2_ROUTER_DNS="1").stdout.splitlines()) == dns_rules
    assert run("dns-firewall-rules", WG2_ROUTER_DNS="0").stdout == ""
    assert rules.index("-A WR_WG2_LAN -j ACCEPT") < rules.index("-A WR_WG2_LAN -j DROP")
    assert "-A WR_WG2_INPUT -i wg2 -p tcp --dport 22 -j ACCEPT" in rules
    for access, lan, internet in (
        ("none", False, False), ("lan", True, False),
        ("internet", False, True), ("full", True, True),
    ):
        run("refresh-firewall", WG2_ACCESS=access)
        rules = (root / "firewall").read_text().splitlines()
        assert ("-A WR_WG2_LAN -j ACCEPT" in rules) == lan
        assert ("-A WR_WG2_INPUT -i wg2 -p tcp --dport 22 -j ACCEPT" in rules) == lan
        assert ("-A WR_WG2_FORWARD -j DROP" in rules) != internet
        assert any(line.startswith("-A WR_WG2_SNAT -s ") for line in rules) == internet
    http_rule = "-A WR_WG2_INPUT -i wg2 -p tcp --dport 8080 -j ACCEPT"
    https_rule = "-A WR_WG2_INPUT -i wg2 -p tcp --dport 8443 -j ACCEPT"
    for access, protocol, http, https in (
        ("lan", "0", True, False), ("full", "1", False, True),
        ("full", "2", True, True), ("internet", "2", False, False),
        ("none", "2", False, False),
    ):
        run("refresh-firewall", WG2_ACCESS=access, WG2_HTTP_PROTO=protocol)
        rules = (root / "firewall").read_text().splitlines()
        assert (http_rule in rules) == http
        assert (https_rule in rules) == https
    run("refresh-firewall", WG2_ACCESS="full", WG2_HTTP_PROTO="2",
        WG2_HTTP_PORT="65536", WG2_HTTPS_PORT="8443 --jump ACCEPT")
    rules = (root / "firewall").read_text().splitlines()
    assert [rule for rule in rules if rule.startswith("-A WR_WG2_INPUT -i wg2 -p tcp ")] == [
        "-A WR_WG2_INPUT -i wg2 -p tcp --dport 22 -j ACCEPT",
    ]

    run("refresh-firewall", WG2_ACCESS="full", WG2_NAT="0")
    rules = (root / "firewall").read_text()
    assert "-A WR_WG2_FORWARD -j DROP" in rules and "-A WR_WG2_SNAT -s" not in rules
    assert "-A WR_WG2_LAN -j ACCEPT" in rules
    run("refresh-firewall", WG2_ACCESS="full", WG2_SSHD="0")
    assert "--dport 22" not in (root / "firewall").read_text()
    assert not run("listen-port", PORT="0", expected=1).stdout
    assert run("handshakes").stdout == "peers=0\nlatest_handshake=0\n"
    report = run("handshakes", HANDSHAKES="peer-one 9\npeer-two 1700000000\npeer-three 0")
    assert report.stdout == "peers=3\nlatest_handshake=1700000000\n"
    assert not run("handshakes", expected=1, HANDSHAKES="peer-one invalid").stdout
    peer_key = "A" * 43 + "="
    assert run("peer-handshakes", HANDSHAKES=peer_key + " 1700000000").stdout == peer_key + "\t1700000000\n"
    assert not run("peer-handshakes", expected=1, HANDSHAKES="bad-key 1700000000").stdout
    assert not run("peer-handshakes", expected=1, HANDSHAKES=peer_key + " invalid").stdout

    before_apply = (root / "log").read_text().splitlines()
    run("apply", "1", "192.168.31.999/24", expected=2)
    assert (root / "log").read_text().splitlines() == before_apply
    run("apply", "1", addr, CHECK_REFRESH_LOCK="1")
    assert (root / "firewall-lock").read_text().strip() == "held"
    run("status")
    run("apply", "1", addr, expected=1, HIDE_ADDRESS="1")
    run("status", expected=4)
    assert "-A WR_WG2_INPUT" not in (root / "firewall").read_text()
    assert "-A WR_WG2_DMZ" not in (root / "firewall").read_text()
    run("apply", "1", addr)
    failed = run("apply", "1", addr, expected=1, FAIL_FIREWALL="1")
    assert "wg2 firewall refresh failed" in failed.stderr
    run("status", expected=4)
    run("apply", "1", addr)
    failed = run("apply", "1", addr, expected=1, FAIL_REFRESH_READ="1")
    assert "wg2 firewall refresh failed" in failed.stderr
    run("status", expected=4)
    assert "-A WR_WG2_SNAT" not in (root / "firewall").read_text()
    run("apply", "1", addr)
    before_managed_start = (root / "log").read_bytes()
    run("start-managed", addr, expected=1)
    assert (root / "log").read_bytes() == before_managed_start
    run("apply", "0", "")
    failed = run("start-managed", addr, expected=1, FAIL_FIREWALL="1", FAIL_DELETE="1")
    assert "wg2 firewall refresh failed" in failed.stderr
    assert "wg2 interface cleanup failed" in failed.stderr
    run("status")
    run("stop")
    run("start-managed", addr, expected=1, FAIL_FIREWALL="1")
    run("status", expected=4)
    run("start-managed", addr)
    run("status")
    run("apply", "0", "")
    run("status", expected=4)
    assert "-A WR_WG2_INPUT" not in (root / "firewall").read_text()
    run("start", addr)
    run("refresh-firewall")
    previous_rules = (root / "firewall").read_bytes()
    before_failed_stop = len((root / "log").read_text().splitlines())
    failed = run("apply", "1", addr, expected=1, KEEP_INTERFACE="1")
    assert "wg2 interface still present after stop" in failed.stderr
    operations = (root / "log").read_text().splitlines()[before_failed_stop:]
    assert "link del dev wg2" in operations
    assert "link add dev wg2 type wireguard" not in operations
    assert (root / "firewall").read_bytes() == previous_rules
    run("status")
    run("stop", expected=1, KEEP_INTERFACE="1")
    run("status")
    run("stop")
    run("stop")
    assert not interface.exists()
    run("status", expected=4)
    assert run("configured-port").stdout == "51821\n"
    assert not run("configured-port", "extra", expected=2).stdout
    run("refresh-firewall")
    assert (root / "firewall").read_text().splitlines() == [
        "*nat", "-F WR_WG2_DMZ", "-F WR_WG2_SNAT", "COMMIT", "*filter", "-F WR_WG2_INPUT", "-F WR_WG2_FORWARD", "-F WR_WG2_LAN", "-A WR_WG2_FORWARD -j DROP", "-A WR_WG2_LAN -j DROP", "COMMIT",
    ]
    assert not run("listen-port", expected=1).stdout
    run("validate", addr, "51820", expected=1, WG1_PORT="51820")
    run("validate", addr, "51822", expected=1, SOCKETS="udp 0 0 0.0.0.0:51822 0.0.0.0:*")
    run("validate", addr, "51822")
    assert run("configured-port", WG2_PORT="51822").stdout == "51822\n"
    start = len((root / "log").read_text().splitlines())
    run("apply", "1", addr, WG2_PORT="51822", WG2_MTU="1300", PORT="51822")
    operations = (root / "log").read_text().splitlines()[start:]
    assert "set wg2 listen-port 51822" in operations
    assert "link set dev wg2 mtu 1300" in operations
    assert "-A WR_WG2_INPUT -p udp --dport 51822 -j ACCEPT" in (root / "firewall").read_text()
    run("apply", "0", "")
    previous = {"wg2_enable": "1", "wg2_address": addr, "wg2_port": "51821",
                "wg2_mtu": "1420", "wg2_endpoint": "old.example", "wg2_access": "internet",
                "wg2_client_dns": "9.9.9.9", "wg2_router_dns": "0"}
    updated = dict(zip(previous, ("1", addr, "51822", "1300", "new.example", "full", "8.8.8.8, 1.1.1.1", "1")))
    for policy, failure, expected in (
        ("0", "start", 4), ("0", "firewall", 4), ("0", "commit", 4),
        ("0", "restore", 5), ("0", "", 0), ("1", "", 0),
    ):
        (root / "nvram-nvram_manual").write_text(policy)
        (root / "committed").unlink(missing_ok=True)
        (root / "failed").unlink(missing_ok=True)
        for key, value in previous.items():
            (root / ("nvram-" + key)).write_text(value)
        (root / "nvram-vpns_wg_port").write_text("51820")
        run("apply", "1", addr, WG2_TRANSACTION="1")
        run("apply-settings", *list(updated.values())[:-2], "127.0.0.1", "1",
            WG2_TRANSACTION="1", expected=2)
        run("apply-settings", *list(updated.values())[:-1], "2",
            WG2_TRANSACTION="1", expected=2)
        assert (root / "nvram-wg2_client_dns").read_text() == previous["wg2_client_dns"]
        run("apply-settings", *updated.values(), WG2_TRANSACTION="1",
            TX_FAILURE=failure, expected=expected)
        assert interface.exists()
        if policy == "1":
            assert not (root / "committed").exists()
        want = previous if failure else updated
        for key, value in want.items():
            assert (root / ("nvram-" + key)).read_text() == value, (failure, key)
        if expected != 5:
            rules = (root / "firewall").read_text()
            assert "-A WR_WG2_INPUT -p udp --dport " + want["wg2_port"] in rules
            assert ("-A WR_WG2_LAN -j ACCEPT" in rules) == (not failure)
            assert dns_rules.issubset(rules.splitlines()) == (not failure)
        run("apply", "0", "", WG2_TRANSACTION="1")
    interface.mkdir()
    run("status", expected=1)
    run("stop", expected=1)
    assert interface.is_dir()
    assert all("wg1" not in line for line in (root / "log").read_text().splitlines())

print(("MIPS BusyBox ash: " if args.target_root else "Host shell: ") +
      "PASS wg2 lifecycle: preflight, verified startup, rollback and ownership (mocked network)")
