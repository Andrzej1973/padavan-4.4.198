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

## QMI candidates

Applying the project 4.4.302 delta to the pinned SDK produces a QMI
driver with the `qmi/raw_ip` interface already present. The original
4.4.198 SDK driver lacks it. Neither source has the two proposed USB
device matches. The SDK rc path still asks for 802.3 framing, and its
MBIM controller is a stub.

The [RM520N candidate patch](../../overlay/padavan-4.4/ports/linux-4.4.302/rm520n-qmi-candidate.patch.xz)
matches USB ID `2c7c:0801`, interface 4 and the `ff/ff/ff` descriptor
from the reported USB composition. It applies to the prepared 4.4.302
source. It is staged for validation outside the firmware recipe.
[RM520N upstream commit](https://github.com/torvalds/linux/commit/e1091e226a2bab4ded1fe26efba2aee1aab06450)

The [RM500Q candidate patch](../../overlay/padavan-4.4/ports/linux-4.4.302/rm500q-qmi-candidate.patch.xz)
matches RM500Q-GL (`2c7c:0800`) by vendor interface class, subclass and
protocol. It rejects the two-endpoint diagnostic interface and enables
DTR and zero-length USB packets for the QMI interface. The RM500Q
disconnect path balances the DTR setup even when the USB descriptor
reports a version below 2.01. Both candidate patches applied together
with zero fuzz to the pinned SDK's QMI driver after the 4.4.302 update.
The RM500Q patch is staged outside the firmware recipe as well.
[RM500Q upstream commit](https://github.com/torvalds/linux/commit/a9ff44f0e61d074f29770413fef6a5452be7b83e)

Start with WR1200JS. Integrate interface matching with rc framing negotiation and
check IPv4 configuration on the raw-IP interface. Retain the 802.3 fallback for
existing modems. Validate the selected USB interface and control node,
SIM/APN checks, addressing and routes, reconnect, and fallback to wired
WAN. Confirm the ROMFS and TRX size before reusing the recipe on USB
recipient boards.

The shared recipe now stages `uqmi` from Nilabsent revision
`d2c5846299949c57a4e867284069900b561dd2a4` for USB boards whose kernel
exposes raw-IP. The staged client built on the host. The CLI accepted
the legacy `--set-data-format 802.3` command and exposed WDA format
negotiation and WDS current settings. The firmware verification step
checks for these commands in the packaged binary. MIPS image verification
and rc address assignment remain pending.

The shared USB preparation now binds a CDC-WDM control node to the selected
WWAN interface using the resolved sysfs device paths. A host fixture with
two control nodes verified that rc selects the matching interface and
returns no match when its device node disappears. This protects existing
QMI and CDC-WDM devices before introducing raw-IP session setup.

The [Nilabsent watcher run on December 27](https://github.com/Andrzej1973/padavan-4.4.198/actions/runs/52073275723)
passed. The open [upstream notification #80](https://github.com/Andrzej1973/padavan-4.4.198/issues/80)
covers libnfnetlink build setup and adds no changes to the modem path.

The raw-IP mode must be selected while the WWAN network device is down.
The SDK currently raises the device before QMI session setup and calls
`start_udhcpc_wan()` even when the control command fails. For the
Quectel raw-IP path, keep the interface down during WDA and sysfs framing
selection, require a successful WDS session and validated IPv4 settings,
and use the standard WAN-up path for routes, firewall and DNS. Existing
802.3 modem profiles continue to use the DHCP path. A driver USB match
alone does not exercise either data path.
