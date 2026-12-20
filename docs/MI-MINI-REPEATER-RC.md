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

## Automatic band selection (implemented 2026-12-19)

`mimini_uplink_band` values `auto5` and `auto2` keep both WISP profiles
associated and let `mimini-uplink` choose the one WAN uses. It switches on
loss of association or of the gateway and returns to the preferred band
after a stable period. Rules, thresholds and checks are in
[mi-mini-port-status.md](mi-mini-port-status.md#automatic-wi-fi-uplink-2026-12-19).
The opposite-band AP plan above is not applied: both APs keep running.
Physical acceptance is NOT RUN.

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

## 802.11k/v/r on both radio bands

Preserve separate Classic controls and saved settings for 802.11k, v
and r on 2.4 GHz and 5 GHz. For each band and feature verify effective
compiler flags, driver support, RC/NVRAM apply and readback, and the
final image. Expose a working control only when the corresponding
driver and backend support it. Keep the saved per-band choices across
reboot and transitions between router and repeater modes.

Verify neighbor reports (k), BSS transition management (v), and fast
transition (r) with compatible clients on both bands. Test with both
repeater uplink directions and verify ordinary client association with
the controls off. Physical acceptance is NOT RUN.

## Band Steering

Add Band Steering for Mi Mini, using WR1200JS as the behavior and Classic
UI reference. Verify the driver interfaces and client observations on
MT7620A (2.4 GHz) and MT7612E (5 GHz) before enabling the service. Keep
factory default OFF and validate enable, disable and settings persistence.

Steer clients only between active AP bands. If repeater mode exposes
just one AP band, suspend steering and preserve the saved preference.
Keep steering decisions independent of APCLI uplink selection. Verify
ordinary associations with steering off, steering with both AP bands
active, and recovery after changing modes. Physical checks are NOT RUN.

### Diagnostic compile evidence

[Radio CI](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/46178035190)
passed at `9889483a` with the optional 5 GHz k/r probe. In the verbose
commands for each driver's `ap_cfg.c`, the MT7612E command defines
`DOT11K_RRM_SUPPORT` and `DOT11R_FT_SUPPORT`. The MT7620A command
defines neither. Neither command defines `DOT11V_WNM_SUPPORT`.
This is compile evidence only. Per-band Classic apply, client behavior,
and Band Steering remain unverified.

### MT7620 swconfig staging

The pinned kernel's swconfig_set_vlan_ports updates the staged PVID of
each untagged member to its VLAN slot. Stage final membership first,
then explicit PVIDs for all switch ports, including zero for unused
ports and the tagged CPU trunk. On return from router mode to repeater
mode, submit an empty membership for slot 2 so the previous WAN cannot
remain in that VLAN. The driver's reset callback only clears the
software tables and initializes slot VIDs, while apply writes the
hardware tables. Read hardware membership and PVIDs after apply before
committing the selected mode in Padavan.
