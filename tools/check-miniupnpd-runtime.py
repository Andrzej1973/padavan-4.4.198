#!/usr/bin/env python3
"""Exercise a host build of the patched MiniUPnPd with real UPnP, NAT-PMP and PCP clients.

Three network namespaces stand for a LAN client, the router and the Internet.
The router has the same chains, firewall jumps and daemon options as rc, first
with a private and then with a public WAN address. Needs root, iptables-legacy and upnpc. This
checks the protocol logic, not the MIPS binary or a physical router.
"""
import argparse
import os
import re
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

LAN, CLIENT = "192.168.1.1", "192.168.1.2"
# Router and remote address: behind a provider NAT, then with a public address (namespaces only).
WAN_CASES = (("private", "100.64.0.2", "100.64.0.1"), ("public", "11.0.0.2", "11.0.0.1"))
SERVER = "import http.server as h; h.HTTPServer(('', {}), h.SimpleHTTPRequestHandler).serve_forever()"
CONFIG = f"""ext_ifname=wan0
ext_allow_private_ipv4=yes
listening_ip=lan0
port=0
enable_upnp=yes
enable_natpmp=yes
upnp_forward_chain=upnp
upnp_nat_chain=upnp
upnp_nat_postrouting_chain=upnp-post
secure_mode=yes
lease_file={{lease}}
presentation_url=http://{LAN}/
system_uptime=yes
notify_interval=60
clean_ruleset_interval=600
clean_ruleset_threshold=10
uuid=75802409-bccb-40e7-8e6c-020000000001
friendly_name=Test
manufacturer_name=Test
manufacturer_url=http://example.invalid/
model_name=Wireless Router
model_description=Test
model_url=http://example.invalid/
model_number=Test
serial=1.0
bitrate_up=100000000
bitrate_down=100000000
allow 21-65535 192.168.1.0/24 21-65535
deny 0-65535 0.0.0.0/0 0-65535
"""


def run(*command, check=True):
    result = subprocess.run(command, capture_output=True, text=True, timeout=30)
    if check and result.returncode:
        raise SystemExit(f"{' '.join(command)}\n{result.stdout}{result.stderr}")
    return result


def inside(space, *command, check=True):
    return run("ip", "netns", "exec", space, *command, check=check)


def iptables(*arguments, check=True):
    return inside("router", "iptables-legacy", *arguments, check=check)


def expect(name, condition, detail=""):
    if not condition:
        rules = iptables("-t", "nat", "-S", "upnp").stdout + iptables("-S", "upnp").stdout
        raise SystemExit(f"FAIL {name}\n{detail}\n{rules}")
    print(f"PASS {name}", flush=True)


def ask(request):
    """Send one NAT-PMP or PCP datagram from the LAN client and return the reply."""
    code = ("import socket,sys; s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM); s.settimeout(5);"
            f"s.sendto(bytes.fromhex(sys.argv[1]),('{LAN}',5351)); print(s.recv(1100).hex())")
    return bytes.fromhex(inside("client", sys.executable, "-c", code, request.hex()).stdout.strip())


def natpmp_map(internal, external, lifetime):
    # The natpmpc tool refuses private external addresses, so send the request directly.
    reply = ask(struct.pack("!BBHHHI", 0, 2, 0, internal, external, lifetime))
    result, port = struct.unpack("!H6xH", reply[2:12])
    return reply[1] == 130 and result == 0, port, reply


def pcp_map(internal, external, lifetime, nonce):
    client = b"\0" * 10 + b"\xff\xff" + socket.inet_aton(CLIENT)
    request = struct.pack("!BBHI", 2, 1, 0, lifetime) + client
    request += nonce + struct.pack("!B3xHH", 6, internal, external) + b"\0" * 10 + b"\xff\xff" + b"\0" * 4
    reply = ask(request)
    return reply[3], struct.unpack("!H", reply[42:44])[0], reply


def network(wan, remote):
    for space in ("client", "router", "inet"):
        run("ip", "netns", "add", space)
        inside(space, "ip", "link", "set", "lo", "up")
    for near, near_space, near_ip, far, far_space, far_ip in (
            ("lan0", "router", LAN + "/24", "eth0", "client", CLIENT + "/24"),
            ("wan0", "router", wan + "/24", "eth0", "inet", remote + "/24")):
        run("ip", "link", "add", near, "netns", near_space, "type", "veth", "peer", "name", far, "netns", far_space)
        for space, name, address in ((near_space, near, near_ip), (far_space, far, far_ip)):
            inside(space, "ip", "address", "add", address, "dev", name)
            inside(space, "ip", "link", "set", name, "up")
    inside("client", "ip", "route", "add", "default", "via", LAN)
    inside("router", "sysctl", "-qw", "net.ipv4.ip_forward=1")
    for rule in ("-t nat -N upnp", "-t nat -N upnp-post", "-N upnp",
                 f"-t nat -A PREROUTING -d {wan} -j upnp",
                 "-t nat -A POSTROUTING -o wan0 -j MASQUERADE",
                 "-t nat -A POSTROUTING -o lan0 -s 192.168.1.0/24 -d 192.168.1.0/24 -j MASQUERADE",
                 "-P FORWARD DROP", "-A FORWARD -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT",
                 "-A FORWARD -i lan0 -o wan0 -j ACCEPT", "-A FORWARD -j upnp"):
        iptables(*rule.split())


def checks(daemon, lease, case, wan):
    # upnpc ignores a gateway with a private external address unless asked.
    options = ("-i",) if case == "private" else ()

    def upnpc(*arguments):
        result = inside("client", "upnpc", "-m", "eth0", *options, *arguments, check=False)
        return result.stdout + result.stderr

    def reachable(space, port):
        return inside(space, "curl", "-s", "-o", "/dev/null", "--max-time", "2",
                      f"http://{wan}:{port}/", check=False).returncode == 0

    status = upnpc("-s")
    expect("SSDP discovery and external address", f"ExternalIPAddress = {wan}" in status, status)
    expect("closed before a mapping exists", not reachable("inet", 18080))
    added = upnpc("-e", "test", "-a", CLIENT, "8080", "18080", "TCP")
    expect("UPnP mapping reaches the client", reachable("inet", 18080), added)
    expect("mapping works from the LAN through the external address", reachable("client", 18080))
    listing = upnpc("-l")
    expect("UPnP mapping list", re.search(rf"TCP\s+18080->{CLIENT}:8080", listing), listing)
    rules = iptables("-t", "nat", "-S", "upnp").stdout
    expect("rules carry no interface name", "18080" in rules and "-i " not in rules, rules)

    other = upnpc("-a", "192.168.1.3", "8080", "18090", "TCP")
    expect("secure mode refuses another host", "18090" not in iptables("-t", "nat", "-S", "upnp").stdout, other)
    low = upnpc("-a", CLIENT, "8080", "20", "TCP")
    expect("port outside the allowed range is refused", "--dport 20 " not in iptables("-t", "nat", "-S", "upnp").stdout, low)

    expect("lease file records the mapping", "TCP:18080:" in lease.read_text())
    iptables("-t", "nat", "-F", "upnp")
    iptables("-F", "upnp")
    expect("firewall restart closes the port", not reachable("inet", 18080))
    daemon.send_signal(signal.SIGUSR1)
    time.sleep(2)
    expect("SIGUSR1 restores the mapping from the lease file", reachable("inet", 18080))
    removed = upnpc("-d", "18080", "TCP")
    expect("UPnP mapping removal", not reachable("inet", 18080), removed)

    accepted, port, reply = natpmp_map(8080, 18081, 60)
    expect("NAT-PMP mapping reaches the client", accepted and port == 18081 and reachable("inet", 18081), reply.hex())
    accepted, _, reply = natpmp_map(8080, 0, 0)
    expect("NAT-PMP mapping removal", accepted and not reachable("inet", 18081), reply.hex())

    nonce = os.urandom(12)
    code, port, reply = pcp_map(8080, 18082, 120, nonce)
    expect("PCP MAP reaches the client", code == 0 and port == 18082 and reachable("inet", 18082), reply.hex())
    code, _, reply = pcp_map(8080, 0, 0, nonce)
    expect("PCP MAP removal", code == 0 and not reachable("inet", 18082), reply.hex())
    expect("daemon is still running", daemon.poll() is None)


def scenario(binary, case, wan, remote):
    print(f"--- {case} WAN address", flush=True)
    processes = []
    with tempfile.TemporaryDirectory() as folder:
        lease, config, log = (Path(folder, name) for name in ("leases", "miniupnpd.conf", "log"))
        lease.touch()
        config.write_text(CONFIG.format(lease=lease))
        try:
            network(wan, remote)
            processes.append(subprocess.Popen(
                ["ip", "netns", "exec", "client", sys.executable, "-c", SERVER.format(8080)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
            with log.open("w") as stream:
                # ip netns exec replaces itself, so this process is the daemon.
                daemon = subprocess.Popen(["ip", "netns", "exec", "router", str(binary), "-d", "-f", str(config),
                                           "-P", str(Path(folder, "pid"))], stdout=stream, stderr=stream)
            processes.append(daemon)
            time.sleep(2)
            try:
                checks(daemon, lease, case, wan)
            except BaseException:
                print(log.read_text()[-6000:], file=sys.stderr)
                raise
        finally:
            for process in processes:
                process.kill()
                process.wait()
            for space in ("client", "router", "inet"):
                run("ip", "netns", "del", space, check=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    binary = parser.parse_args().binary.resolve()
    for case in WAN_CASES:
        scenario(binary, *case)
    print("PASS MiniUPnPd UPnP, NAT-PMP and PCP behaviour in network namespaces")


if __name__ == "__main__":
    main()
