# USB cellular modem update

The pinned Padavan SDK ships USB ModeSwitch 2.6.0 and drives it directly
from rc. The shared recipe stages the C program from the upstream 2.6.3
archive and selected cellular rules from the 20261111 data archive.
It retains the existing Padavan install layout and skips IDs for which
the SDK already supplies a rule or a device-specific variant.
The upstream 2.6.3 C program still reports 2.6.2 in its version string.
[USB ModeSwitch release metadata](https://www.draisberghof.de/usb_modeswitch/usb-modeswitch-versions.xml)

The local check staged the source with the pinned SDK Makefile, preserved
a device-specific fixture and expanded the existing build and ROMFS make
targets. MIPS image and USB hardware checks are pending. The 20261111
database release does not add RM500Q or RM520N support.

## Quectel QMI on Linux 4.4.302

Applying the project 4.4.302 delta to the pinned SDK produces a QMI
driver with the `qmi/raw_ip` interface already present. The original
4.4.198 SDK driver lacks it. Neither source has the two proposed USB
device matches. The SDK rc path still asks for 802.3 framing, and its
MBIM controller is a stub.

The [RM520N candidate patch](../../overlay/padavan-4.4/ports/linux-4.4.302/rm520n-qmi-candidate.patch.xz)
matches USB ID `2c7c:0801`, interface 4 and the `ff/ff/ff` descriptor
from the reported USB composition. It applies to the prepared 4.4.302
source. The shared USB recipe applies the patch on the raw-IP-capable kernel.
[RM520N upstream commit](https://github.com/torvalds/linux/commit/e1091e226a2bab4ded1fe26efba2aee1aab06450)

The [RM500Q candidate patch](../../overlay/padavan-4.4/ports/linux-4.4.302/rm500q-qmi-candidate.patch.xz)
matches RM500Q-GL (`2c7c:0800`) by vendor interface class, subclass and
protocol. It rejects the two-endpoint diagnostic interface and enables
DTR and zero-length USB packets for the QMI interface. The RM500Q
disconnect path balances the DTR setup even when the USB descriptor
reports a version below 2.01. Both candidate patches applied together
with zero fuzz to the pinned SDK's QMI driver after the 4.4.302 update.
The same recipe applies the RM500Q patch.
[RM500Q upstream commit](https://github.com/torvalds/linux/commit/a9ff44f0e61d074f29770413fef6a5452be7b83e)

The shared USB recipe stages `uqmi` from Nilabsent revision
`d2c5846299949c57a4e867284069900b561dd2a4` and preserves the SDK's
QMI client and session handle files. The ROMFS verification checks
the QMI commands, the IPv4 handoff marker and both USB product aliases
in `qmi_wwan.ko`. Boards using the legacy kernel keep the original
QMI client. Boards without USB skip USB modem preparation.

The shared USB preparation now binds a CDC-WDM control node to the selected
WWAN interface using the resolved sysfs device paths. A host fixture with
two control nodes verified that rc selects the matching interface and
returns no match when its device node disappears. This protects existing
QMI and CDC-WDM devices before introducing raw-IP session setup.

The [Nilabsent watcher run on December 27](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/52073275723)
passed. The open [upstream notification #80](https://github.com/Andrzej1973/padavan-4.4.198/issues/80)
covers libnfnetlink build setup and adds no changes to the modem path.

For USB IDs `2c7c:0800` and `2c7c:0801`, rc keeps the WWAN
interface down during WDA and sysfs framing selection. It confirms the
modem reports raw-IP before switching the kernel interface. It starts an
IPv4 WDS session and passes the modem-provided IPv4 address, subnet,
gateway and DNS to the standard WAN-up path. On failure it attempts
session teardown and leaves the interface down. On USB WAN stop, rc
uses the retained WDS client and the exact packet data handle. Other modem IDs
continue to use the existing path.

Local validation applied the shared preparation to the pinned SDK
driver and rc sources with real donor command sources. A host syntax
probe covered the new raw-IP rc functions, and recipient replay passed
for all 12 recipient boards. Target image and physical modem tests
remain pending.

## WAN fallback

Padavan's USB modem backup priority (`modem_prio=2`) switches based
on the Ethernet WAN link. When the port loses link, rc can select the
modem. When Ethernet link returns, rc can select wired WAN and tear down
the modem session. This behavior does not detect a provider outage when
Ethernet link stays up.

Internet-aware failover needs probes bound to wired WAN so that a
working modem does not make the wired checks pass. Recovery should also
be confirmed over wired WAN before stopping the modem session. Use
separate failure and recovery thresholds to avoid frequent switching.

The SDK's `start_wan()` currently resets the wired address before
starting the modem and manages only one WAN unit. A wired recovery
probe therefore needs a separate lease or session with isolated
routes while the modem is active. Reusing the main default route
would probe the modem. Reusing `try_wan_reconnect()` to probe would
stop the active modem before verifying wired recovery. The existing
link-based mode remains available while the separate probe path is
implemented.

The shared USB recipe now adds the one-shot
\`detect_internet -I <interface>\` probe. It uses the configured TCP test
endpoints and binds each socket to the requested device before calling
\`connect()\`. It returns success only for a connection through that
device, fails for invalid interfaces and never falls back to the modem
route. It does not start the detector daemon or update its state. The
host test connected over loopback, rejected an invalid device and
confirmed that binding to Ethernet could not reach the loopback listener.
The USB ROMFS now includes a dedicated udhcpc callback for a parallel
wired IPv4 lease. It installs the address as /32 and uses its own
source rule and routing table. It leaves the main default route and
resolver configuration alone. A host command fixture checked initial
bind, renewal, release, invalid offers and rollback after failure.
The automatic controller still needs to manage the callback lifecycle
and decide when to switch in either direction.

**NOT TESTED ON HARDWARE.**
