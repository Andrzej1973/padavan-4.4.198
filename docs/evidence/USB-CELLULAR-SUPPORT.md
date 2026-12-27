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

In Classic, open the Internet panel from the network map and select
**USB backup on Internet loss (IPv4 WAN)** in the modem-priority list.
Enable and configure the USB modem first. The new mode applies to a
wired IPv4 WAN configured with DHCP, a static address or single-session PPPoE. The existing link-based
priority remains available.

With the modem ready, the firmware switches after three consecutive
failed wired reachability samples. During the backup it runs a separate
wired DHCP client or stages the configured static address and gateway.
The resulting /32 address, source rule and routing
table are used for TCP probes bound to both the wired interface and its
probe address. They leave the main default route and DNS unchanged.
Three consecutive successful wired tests trigger the normal WAN
reconnect, which ends the USB modem session. This can interrupt existing
connections because the public address and default route can change.

The host fixture exercised the failure threshold, a transient outage,
refusal to switch back without a valid wired lease, and return to wired
WAN after successful probes. The shared recipe applied the rc, WebUI and
dictionary changes to pinned SDK source. Recipient replay passed for
all 12 recipient boards.

For PPPoE the router establishes a probe session using the configured
WAN credentials, access concentrator and service settings. It requests
neither a default route nor peer DNS. Dedicated PPP hooks install and
remove probe-only routes. Three successful checks trigger the regular
WAN reconnect, which closes the probe and USB sessions and starts the
normal PPPoE session. This mode excludes PPPoE multi-WAN. Local tests
checked patch staging and isolated route installation and removal.

## Build 59 failure

All three profiles failed while compiling `usb_modem.o`. The new
`IFUP` expression expands to `IFF_UP | IFF_RUNNING` in the SDK's
`netutils.h`. The source now includes `<net/if.h>` before `rc.h`.
The pinned-source staging test verified the include order and the
raw-IP syntax fixture and recipient replay passed locally.
The original run produced no firmware bundle.
[Build 59 and diagnostic artifacts](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/52115592658)

**NOT TESTED ON HARDWARE.**
