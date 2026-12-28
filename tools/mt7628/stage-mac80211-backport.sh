#!/usr/bin/env bash
# Extract the wireless stack paired with the pinned LEDE mt76 driver.
set -euo pipefail

archive=$(realpath -- "${1:?Pinned compat-wireless archive is required}")
output=${2:?New backport staging directory is required}
expected=75e6d39e34cf156212a2509172a4a62b673b69eb4a1d9aaa565f7fa719fa2317
actual=$(sha256sum < "$archive")
if [[ "${actual%% *}" != "$expected" ]]; then
    echo "Unexpected compat-wireless-2017-01-31 archive checksum" >&2
    exit 1
fi

mkdir -- "$output"
tar -xf "$archive" --strip-components=1 -C "$output"
test -f "$output/include/net/mac80211.h"
test -f "$output/include/net/cfg80211.h"

# Late Linux 4.4 already exports the LED setter and uses flag-based GUP.
# This wireless-only configuration does not use the frame-vector shim.
sed -i 's/KERNEL_VERSION(4,6,0)/KERNEL_VERSION(4,4,0)/g' "$output/backport-include/linux/mm.h"
sed -i 's/KERNEL_VERSION(4,5,0)/KERNEL_VERSION(4,4,0)/' "$output/backport-include/linux/leds.h"
sed -i 's/^#if LINUX_VERSION_CODE >= KERNEL_VERSION(3,19,0)$/#if LINUX_VERSION_CODE >= KERNEL_VERSION(3,19,0) \&\& LINUX_VERSION_CODE < KERNEL_VERSION(4,4,0)/' "$output/compat/backport-4.5.c"
# The SDK defines current_user_ns as an inline function without USER_NS.
sed -i 's/^#ifndef current_user_ns$/#if LINUX_VERSION_CODE < KERNEL_VERSION(4,4,0) \&\& !defined(current_user_ns)/' "$output/backport-include/linux/cred.h"

python3 - "$output" <<'PY'
from pathlib import Path
import sys

root = Path(sys.argv[1])
# The pinned SDK takes a siphash key pointer for per-queue flow hashing.
fq = root / "include/net/fq.h"
source = fq.read_text()
if source.count("u32 perturbation;") != 1:
    raise SystemExit("Unexpected fair queue key declaration")
source = source.replace("#define __NET_SCHED_FQ_H\n",
                        "#define __NET_SCHED_FQ_H\n\n#include <linux/siphash.h>\n", 1)
fq.write_text(source.replace("u32 perturbation;", "siphash_key_t perturbation;", 1))

fq_impl = root / "include/net/fq_impl.h"
source = fq_impl.read_text()
for before, after in (
    ("#include <net/fq.h>", "#include <linux/random.h>\n#include <net/fq.h>"),
    ("skb_get_hash_perturb(skb, fq->perturbation)", "skb_get_hash_perturb(skb, &fq->perturbation)"),
    ("fq->perturbation = prandom_u32();", "get_random_bytes(&fq->perturbation, sizeof(fq->perturbation));"),
):
    if source.count(before) != 1:
        raise SystemExit("Unexpected fair queue implementation")
    source = source.replace(before, after, 1)
fq_impl.write_text(source)

led_compat = root / "compat/backport-4.5.c"
source = led_compat.read_text()
start = source.index("static void devm_led_trigger_release(")
end = source.index("EXPORT_SYMBOL_GPL(devm_led_trigger_register);", start)
led_compat.write_text(source[:start] + source[end + len("EXPORT_SYMBOL_GPL(devm_led_trigger_register);"):])
led_header = root / "backport-include/linux/leds.h"
source = led_header.read_text()
start = source.rindex("#if", 0, source.index("#define devm_led_trigger_register"))
end = source.index("#endif", start)
led_header.write_text(source[:start] + source[source.index("\n", end) + 1:])
nl80211 = root / "net/wireless/nl80211.c"
source = nl80211.read_text()
if "genl_family_attrbuf(&nl80211_fam)" not in source or "nla_memdup(attr, GFP_KERNEL)" not in source:
    raise SystemExit("Unexpected nl80211 source")
source = source.replace("genl_family_attrbuf(&nl80211_fam)", "nl80211_fam.attrbuf")
nl80211.write_text(source.replace("nla_memdup(attr, GFP_KERNEL)",
                                  "kmemdup(nla_data(attr), nla_len(attr), GFP_KERNEL)"))

iface = root / "net/mac80211/iface.c"
source = iface.read_text()
stats_start = source.index("static void\nieee80211_get_stats64(")
stats_end = source.index("\n}\n", stats_start)
source = (source[:stats_start] + source[stats_start:stats_end].replace(
    "static void\n", "static struct rtnl_link_stats64 *\n", 1)
    + "\n\treturn stats;" + source[stats_end:])
limits = "\t\t/* MTU range: 256 - 2304 */\n\t\tndev->min_mtu = 256;\n\t\tndev->max_mtu = IEEE80211_MAX_DATA_LEN;\n\n"
if source.count(limits) != 1:
    raise SystemExit("Unexpected mac80211 MTU setup")
source = source.replace(limits, "", 1)
callback = """static int mi4c_change_mtu(struct net_device *dev, int mtu)
{
	if (mtu < 256 || mtu > IEEE80211_MAX_DATA_LEN)
		return -EINVAL;
	dev->mtu = mtu;
	return 0;
}

"""
for name in ("dataif", "monitorif"):
    declaration = f"static const struct net_device_ops ieee80211_{name}_ops = {{\n"
    if source.count(declaration) != 1:
        raise SystemExit(f"Unexpected mac80211 {name} operations")
    source = source.replace(declaration, declaration + "\t.ndo_change_mtu = mi4c_change_mtu,\n", 1)
    if name == "dataif":
        source = source.replace(declaration, callback + declaration, 1)
iface.write_text(source)
PY
