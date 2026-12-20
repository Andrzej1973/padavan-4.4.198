"""Keep local printer listeners reachable through the LAN bridge only."""
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
source = path.read_text()
for name, lan in (
    ("ipt_filter_rules", "lan_if"),
    ("ipt_filter_default", "IFNAME_BR"),
    ("ip6t_filter_rules", "lan_if"),
    ("ip6t_filter_default", "IFNAME_BR"),
):
    pattern = rf"(\n{name}\([^{{]*\{{.*?\n\tdtype = \"INPUT\";\n)"
    rule = (
        '\tfprintf(fp, "-A INPUT ! -i %s -p tcp --dport 515 -j DROP\\n", ' + lan + ');\n'
        '\tfprintf(fp, "-A INPUT ! -i %s -p tcp --dport 9100 -j DROP\\n", ' + lan + ');\n'
    )
    source, count = re.subn(pattern, lambda match: match[0] + rule, source, count=1, flags=re.S)
    if count != 1:
        raise SystemExit(f"Could not locate INPUT generator: {name}")
path.write_text(source)
