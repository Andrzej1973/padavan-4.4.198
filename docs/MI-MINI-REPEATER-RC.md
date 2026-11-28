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
