# Mi Mini R1CM: router and repeater integration

The pinned SDK's Classic operating-mode form uses `sw_mode` values 1
(router), 3 (AP), and 4 (router without NAT). Preserve these values.
Store the Mi Mini repeater selection and its station profile separately
from stock router settings.

In `trunk/user/rc/net_wifi.c`, `get_apcli_wisp_ifname()` selects a
configured interface and checks 2.4 GHz first. It does not establish
association. A manual 5 GHz selection must exclude the 2.4 GHz
candidate before APCLI startup and WAN selection. In automatic mode,
activate the opposite AP band only after observing association for the
current attempt. An interface that is merely UP is insufficient.

The stock Classic status code in `trunk/user/httpd/ralink.c` already
queries `SIOCGIWAP` on the APCLI interface in
`get_apcli_peer_connected()` and requires a nonzero peer BSSID. Use
this read-only driver query as the starting point for the RC observer.
Bind each observation to the selected APCLI and the current attempt.
Check disconnected, association, and post-reconnect responses separately
on the MT7620A and MT7612E drivers before using it to switch the AP band.

`start_wifi_apcli_rt()` and `start_wifi_apcli_wl()` may add APCLI to
the LAN bridge when WISP is off or AP mode is active. The repeater
integration must choose one forwarding model explicitly and verify
that the uplink does not become both the WAN and a LAN bridge port.
Keep Ethernet administration available during mode changes and loss
of association. Returning to router mode must restore the saved
router configuration.

Host planning checks cover manual mismatch, unknown association and
both opposite-band pairs. Classic, RC integration, forwarding and
physical acceptance are still NOT RUN.

## Ethernet in repeater mode

Keep every physical LAN port usable. Automatically move the physical WAN
jack into the LAN bridge in repeater mode, including with a wireless uplink.
Restore the stock WAN/LAN split when returning to router mode.

Support a wired uplink to the primary router through the repurposed WAN
jack or an ordinary LAN port. In wired uplink mode Mi Mini acts as an AP
and Ethernet bridge. The primary router supplies DHCP and routing. Disable
the wireless uplink in this mode to avoid parallel paths and a bridge loop.
Retain local Ethernet administration through mode changes.

Verify LAN traffic on each jack, wired uplink through the former WAN jack,
wireless uplink in both bands with wired clients, and WAN restoration after
returning to router mode. Port mapping and hardware results are NOT RUN.

## Router mode: swap WAN and LAN jacks

Allow the user to select a physical LAN jack as WAN in Classic. The
original WAN jack then becomes a regular LAN jack. Keep the other LAN
jack in LAN, and offer a return to the factory mapping. Preserve WAN
connection settings across the swap. Store the router mapping separately
from the all-LAN repeater topology and restore it on return to router mode.

Use WR1200JS WAN reassignment as the UI and lifecycle reference. Its
MT7621 port IDs, VLAN masks and CPU ports are not the Mi Mini mapping.
Derive Mi Mini masks from the MT7620A switch and board configuration.
Change VLAN membership and link monitoring together. Verify management
access, DHCP, WAN routing, isolation and rollback on every supported
swap. Implementation and physical checks are NOT RUN.
