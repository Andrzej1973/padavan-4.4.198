"""Changes of the WR1200JS and Mi Mini releases since the previous published build."""
ZAPRET2_FIX = (
    "**Zapret2 now starts.** In build #{previous} it did not work with any strategy, on every profile: `nfqws2` stopped at once "
    "and the service answered `nfqws2 failed to start`. The program is built with Lua 5.1, but `zapret-lib.lua` used `goto`, "
    "which Lua 5.1 does not have. The library is corrected. In the images of build #{previous} none of the five built-in "
    "strategies started in an emulator. If Zapret2 was switched on in the old build, it begins to process traffic after the update."
)
SINCE_LAST_RELEASE = (
    "Zapret2 address lists accept spaces, commas and new lines.",
    "WireGuard and AmneziaWG server: the firewall rules stay after a firewall restart, and the router can be the DNS server of "
    "the clients (off by default).",
    "USB modems: USB ModeSwitch 2.6.3 with new rules, and Quectel RM500Q and RM520N in QMI mode.",
    "USB backup of the Internet: when a wired IPv4 WAN (DHCP, static address or one PPPoE session) loses the Internet, the router "
    "changes to the USB modem and later returns. It is off by default.",
    "USB cameras (UVC) and USB audio devices are supported by the kernel.",
    "The list of DNS-over-TLS servers for Stubby is refreshed.",
    "Removed: the helper for PPTP clients behind the router. Other GRE tunnels are still tracked.",
)
UNTESTED = "None of these changes has been tried on a router. Zapret2 was started in an emulator only; whether a strategy passes the blocking of a provider was not checked."


def changes(previous):
    return (ZAPRET2_FIX.format(previous=previous), *SINCE_LAST_RELEASE, UNTESTED)
