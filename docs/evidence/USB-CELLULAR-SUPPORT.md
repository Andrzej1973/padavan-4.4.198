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

Compare Quectel RM500Q-GL (`2c7c:0800`) and RM520N (`2c7c:0801`)
against the pinned driver and the Linux 4.4.302 overlay. The SDK QMI
driver lacks these matches and a `qmi/raw_ip` interface. The SDK rc
path asks for 802.3 framing, and its MBIM controller is a stub.
[Current Linux QMI driver](https://github.com/torvalds/linux/blob/master/drivers/net/usb/qmi_wwan.c) ·
[Quectel USB guide](https://quectel.com/content/uploads/2024/04/Quectel_UMTS_LTE_5G_Linux_USB_Driver_User_Guide_V3.2.pdf)

Start with WR1200JS. Backport interface matching and raw-IP support
together with rc framing negotiation. Retain the 802.3 fallback for
existing modems. Validate the selected USB interface and control node,
SIM/APN checks, addressing and routes, reconnect, and fallback to wired
WAN. Confirm the ROMFS and TRX size before reusing the recipe on USB
recipient boards.
