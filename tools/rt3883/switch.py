"""The Padavan 3.4 RTL8367M driver on Linux 4.4, with a movable WAN socket.

rc moves the WAN role with commands 66 and 67 of the MT7621 switch driver
(.internal/firmware/overlay/padavan-4.4/patches/wan-port-runtime.diff). Here they take the socket
number itself: 0 is the WAN socket, 1 to 4 are LAN1 to LAN4. The socket that
gives the role away joins no VLAN and forwards only to itself.
"""
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = "trunk/linux-3.4.x/drivers/net/rtl8367"
COMMANDS = """/////////////////////////////////////////////////
// WAN ROLE CONTROL
/////////////////////////////////////////////////

#define RTL8367_IOCTL_WAN_PORT_X_SET		66
#define RTL8367_IOCTL_WAN_PORT_X_GET		67

"""
STATE = """
/* Socket and port that carry the WAN role; the board socket by default. */
static u32 g_wan_socket                          = SWAPI_PORT_WAN;
static u32 g_wan_port_x                          = WAN_PORT_X;

static u32 lan_ports_mask(void)
{
	return MASK_LAN_PORTS_ALL & ~(1u << g_wan_port_x);
}
"""
ISOLATE = """	fwd_mask_lan.bits[0] = get_phy_ports_mask_lan(1);

	/* The board WAN socket stays alone while another socket has its role. */
	if (g_wan_port_x != WAN_PORT_X) {
		fwd_mask.bits[0] = MASK_WAN_PORT_X;
		rtk_port_isolation_set(WAN_PORT_X, fwd_mask);
	}
"""
SKIP = """		mask_ingress |= (1u << i);

		/* Ingress filtering drops everything: this port is not in VLAN 1. */
		if (i == WAN_PORT_X) {
			pvlan_member[i].pvid = 1;
			continue;
		}
"""
CHANGE = """static int change_wan_socket(u32 socket)
{
	int power_changed;
	u32 port_x;

	if (socket > SWAPI_PORT_LAN4)
		return -EINVAL;

	port_x = (socket == SWAPI_PORT_WAN) ? WAN_PORT_X : get_port_from_uapi(socket);
	if (port_x == g_wan_port_x)
		return 0;

	/* The same power cycle as for a bridge change, for the old and the new port. */
	power_changed = change_wan_lan_ports_power(0, 1);
	if (g_port_phy_power[port_x]) {
		rtk_port_Enable_set(port_x, DISABLED, 0);
		power_changed = 1;
	}
	if (power_changed)
		msleep(500);

	g_wan_socket = socket;
	g_wan_port_x = port_x;

	asic_bridge_isolate(g_wan_bridge_mode, g_wan_bridge_isolated_mode);
	asic_vlan_bridge_isolate(g_wan_bridge_mode, 1, 1, 1);

	if (power_changed) {
		change_wan_lan_ports_power(1, 0);
		change_wan_lan_ports_power(1, 1);
	}

	return 0;
}

"""
IOCTL = """	case RTL8367_IOCTL_WAN_PORT_X_SET:
		if (copy_from_user(&uint_value, (int __user *)arg, sizeof(int)))
			ioctl_result = -EFAULT;
		else
			ioctl_result = change_wan_socket(uint_value);
		break;
	case RTL8367_IOCTL_WAN_PORT_X_GET:
		put_user(g_wan_socket, (unsigned int __user *)arg);
		break;

"""


def movable_wan(target, edit):
    driver = target / "rtl8367_drv.c"
    text = driver.read_text(encoding="latin-1")
    for name, value, count in (("WAN_PORT_X", "g_wan_port_x", 14), ("MASK_WAN_PORT_X", "(1u << g_wan_port_x)", 7),
                               ("MASK_LAN_PORTS_ALL", "lan_ports_mask()", 5)):
        # The branches for a WAN port in an MT7530 are not compiled here; they change as well.
        text, found = re.subn(rf"\b{name}\b", value, text)
        if found < count:
            raise SystemExit(f"Expected at least {count} uses of {name} in the switch driver, found {found}")
    driver.write_text(text, encoding="latin-1", newline="\n")
    edit(driver,
         ("static u32 g_vlan_cleared                        = 0;\n", STATE.lstrip("\n") +
          "\nstatic u32 g_vlan_cleared                        = 0;\n", 1),
         ("	switch (port_id)\n	{\n	case g_wan_port_x:\n		port_desc = \"WAN\";\n		break;\n",
          "	if (port_id == g_wan_port_x)\n		return \"WAN\";\n\n	switch (port_id)\n	{\n", 1),
         ("	fwd_mask_lan.bits[0] = get_phy_ports_mask_lan(1);\n", ISOLATE, 1),
         ("		mask_ingress |= (1u << i);\n", SKIP, 1),
         ("static int change_led_mode_group0(u32 led_mode)\n", CHANGE +
          "static int change_led_mode_group0(u32 led_mode)\n", 1))
    header = target / "rtl8367_ioctl.h"
    anchor = "/////////////////////////////////////////////////\n// USER CONTROL\n"
    edit(header, (anchor, COMMANDS + anchor, 1))
    anchor = "	case RTL8367_IOCTL_STORM_UNICAST_UNK:\n"
    edit(target / "rtl8367_ioctl.c", (anchor, IOCTL + anchor, 1))


def stage(kernel, donor, edit):
    target = kernel / "drivers/net/rtl8367"
    shutil.copytree(donor / SOURCE, target,
                    ignore=shutil.ignore_patterns("api_8367b", "mt7530_mcm.*", "ralink_mdio.*"))
    shutil.copyfile(HERE / "rtl8367.Kconfig", target / "Kconfig")
    shutil.copyfile(HERE / "ralink_gpio.h", target / "ralink_gpio.h")
    edit(target / "ralink_smi.c",
         ("#include <ralink/ralink_gpio.h>", '#include "ralink_gpio.h"', 1),
         ("	g_gpio_sck = gpio_sck;\n",
          "	g_gpio_sck = gpio_sck;\n\n"
          '	if (gpio_request(gpio_sda, "rtl8367 data") || gpio_request(gpio_sck, "rtl8367 clock"))\n'
          '		printk(KERN_ERR "rtl8367: the management GPIOs are not available\\n");\n', 1))
    movable_wan(target, edit)
    # rc and httpd of the SDK look for the interface header next to the RAETH driver.
    shutil.copyfile(target / "rtl8367_ioctl.h", kernel / "drivers/net/ethernet/raeth/rtl8367c/rtl8367_ioctl.h")
    edit(kernel / "drivers/net/Makefile",
         ("obj-$(CONFIG_WLAN) += wireless/\n", "obj-$(CONFIG_RTL8367) += rtl8367/\nobj-$(CONFIG_WLAN) += wireless/\n", 1))
    edit(kernel / "drivers/net/Kconfig",
         ('source "drivers/net/plip/Kconfig"\n',
          'source "drivers/net/rtl8367/Kconfig"\n\nsource "drivers/net/plip/Kconfig"\n', 1))
