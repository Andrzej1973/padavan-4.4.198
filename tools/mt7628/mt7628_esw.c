/*
 * /dev/mtk_esw for the MT7628 built-in switch.
 *
 * Padavan's rc and httpd ask this device for cable, speed and traffic state.
 * The vendor RAETH driver provides it on MT7621. The MT7628 boards use the
 * LEDE frame engine with swconfig, which has no such device.
 *
 * esw_rt3050.c includes this file, because its registers and port state are
 * private there. The mutex of swconfig protects both users.
 *
 * VLANs belong to swconfig: requests that would change them, and options that
 * this switch does not have, return -EOPNOTSUPP.
 *
 * The esw node lists the switch ports of the sockets: padavan,ports = <WAN LAN1 LAN2 ...>.
 *
 * This program is free software; you can redistribute it and/or modify it
 * under the terms of the GNU General Public License version 2.
 */
#include <linux/delay.h>
#include <linux/fs.h>
#include <linux/mii.h>
#include <linux/of_platform.h>
#include <linux/uaccess.h>

#include "mt7628_esw.h"
#include "../raeth/mtk_esw/ioctl.h"

#define SOCKETS_MAX	5
#define PORT_CPU	6
#define VID_LAN		1
#define VID_WAN		2
#define LED_OFF		11

/* The layout that rc and httpd use for the RT3050 switch family. */
struct esw_mib_counters {
	u32 tx_good;
	u32 tx_bad;
	u32 rx_good;
	u32 rx_bad;
};

static struct rt305x_esw *bridge_esw;
static u32 bridge_port[SOCKETS_MAX];
static int bridge_sockets;
static u32 bridge_mode[SOCKETS_MAX];
static atomic_t bridge_event = ATOMIC_INIT(1);
/* The hardware counts frames in 16 bits: good in the low half, bad in the high one. */
static struct {
	u32 last_tx, last_rx;
	struct esw_mib_counters total;
} bridge_count[SOCKETS_MAX];

/* The socket with the WAN role; -1 in access point and repeater modes. */
static int wan_socket(void)
{
	int i;

	for (i = 0; i < bridge_sockets; i++)
		if (esw_get_pvid(bridge_esw, bridge_port[i]) == VID_WAN)
			return i;
	return -1;
}

/* Socket 0 is the logical WAN: it follows the socket that swconfig selected. */
static int resolve(u32 socket)
{
	int wan;

	if (socket >= bridge_sockets)
		return -EINVAL;
	if (socket != SWAPI_PORT_WAN)
		return socket;
	wan = wan_socket();
	return wan < 0 ? 0 : wan;
}

static u32 link_up(int socket)
{
	return esw_r32(bridge_esw, RT305X_ESW_REG_POA) >>
	       (RT305X_ESW_LINK_S + bridge_port[socket]) & 1;
}

static u32 speed_status(int socket)
{
	u32 poa = esw_r32(bridge_esw, RT305X_ESW_REG_POA);
	u32 port = bridge_port[socket], value;

	if (!(poa >> (RT305X_ESW_LINK_S + port) & 1))
		return 0;
	value = 1 << 16 | (poa >> (RT305X_ESW_DUPLEX_S + port) & 1) << 8 |
		(poa >> (RT305X_ESW_SPD_S + port) & 1);
	/* The switch does not report the negotiated pause mode: show the setting. */
	if ((bridge_mode[socket] >> 8 & 3) == SWAPI_LINK_FLOW_CONTROL_TX_RX)
		value |= 3 << 9;
	return value;
}

static u32 group_link(int want_wan)
{
	int i, wan = wan_socket();

	for (i = 0; i < bridge_sockets; i++)
		if ((i == wan) == want_wan && link_up(i))
			return 1;
	return 0;
}

static void count(int socket)
{
	u32 tx = esw_r32(bridge_esw, RT5350_ESW_REG_PXTPC(bridge_port[socket]));
	u32 rx = esw_r32(bridge_esw, RT305X_ESW_REG_PXPC(bridge_port[socket]));
	struct esw_mib_counters *total = &bridge_count[socket].total;

	total->tx_good += (u16)(tx - bridge_count[socket].last_tx);
	total->tx_bad += (u16)((tx >> 16) - (bridge_count[socket].last_tx >> 16));
	total->rx_good += (u16)(rx - bridge_count[socket].last_rx);
	total->rx_bad += (u16)((rx >> 16) - (bridge_count[socket].last_rx >> 16));
	bridge_count[socket].last_tx = tx;
	bridge_count[socket].last_rx = rx;
}

/* rc asks every two seconds, which also keeps the narrow counters up to date. */
static u32 link_changed(void)
{
	static u32 last = ~0u;
	u32 now = 0;
	int i, changed;

	for (i = 0; i < bridge_sockets; i++) {
		count(i);
		now |= link_up(i) << i;
	}
	changed = atomic_xchg(&bridge_event, 0) || now != last;
	last = now;
	return changed;
}

static int phy_write_reg(int socket, u32 reg, u16 value)
{
	return rt305x_mii_write(bridge_esw, bridge_port[socket], reg, value) ? -EIO : 0;
}

/* The built-in PHYs are 10/100; "1000FD" falls back to automatic. */
static int port_negotiate(int socket)
{
	static const struct { u16 advertise, bmcr; } modes[] = {
		[SWAPI_LINK_SPEED_MODE_AUTO] = { ADVERTISE_ALL, BMCR_ANENABLE | BMCR_SPEED100 | BMCR_FULLDPLX },
		[SWAPI_LINK_SPEED_MODE_AUTO_1000_FD] = { ADVERTISE_ALL, BMCR_ANENABLE | BMCR_SPEED100 | BMCR_FULLDPLX },
		[SWAPI_LINK_SPEED_MODE_AUTO_100_FD] = { ADVERTISE_100FULL, BMCR_ANENABLE | BMCR_SPEED100 | BMCR_FULLDPLX },
		[SWAPI_LINK_SPEED_MODE_AUTO_100_HD] = { ADVERTISE_100HALF, BMCR_ANENABLE | BMCR_SPEED100 },
		[SWAPI_LINK_SPEED_MODE_AUTO_10_FD] = { ADVERTISE_10FULL, BMCR_ANENABLE | BMCR_FULLDPLX },
		[SWAPI_LINK_SPEED_MODE_AUTO_10_HD] = { ADVERTISE_10HALF, BMCR_ANENABLE },
		[SWAPI_LINK_SPEED_MODE_FORCE_100_FD] = { ADVERTISE_100FULL, BMCR_SPEED100 | BMCR_FULLDPLX },
		[SWAPI_LINK_SPEED_MODE_FORCE_100_HD] = { ADVERTISE_100HALF, BMCR_SPEED100 },
		[SWAPI_LINK_SPEED_MODE_FORCE_10_FD] = { ADVERTISE_10FULL, BMCR_FULLDPLX },
		[SWAPI_LINK_SPEED_MODE_FORCE_10_HD] = { ADVERTISE_10HALF, 0 },
	};
	u32 speed = bridge_mode[socket] & 0x0f;
	u16 advertise, bmcr;
	int ret;

	if (speed >= ARRAY_SIZE(modes))
		return -EINVAL;
	advertise = modes[speed].advertise | ADVERTISE_CSMA;
	if ((bridge_mode[socket] >> 8 & 3) == SWAPI_LINK_FLOW_CONTROL_TX_RX)
		advertise |= ADVERTISE_PAUSE_CAP;
	bmcr = modes[speed].bmcr;
	ret = phy_write_reg(socket, MII_ADVERTISE, advertise);
	if (!ret && !(bmcr & BMCR_ANENABLE)) {
		/* The partner notices a forced mode only after the link drops. */
		ret = phy_write_reg(socket, MII_BMCR, bmcr | BMCR_PDOWN);
		msleep(500);
	}
	if (!ret)
		ret = phy_write_reg(socket, MII_BMCR,
				    bmcr & BMCR_ANENABLE ? bmcr | BMCR_ANRESTART : bmcr);
	return ret;
}

/* The port state is shared with swconfig, so that "apply" keeps it. */
static int port_power(int socket, int on)
{
	struct esw_port *port = &bridge_esw->ports[bridge_port[socket]];
	unsigned int mask;

	if ((bridge_mode[socket] & 0x0f) == SWAPI_LINK_SPEED_MODE_FORCE_POWER_OFF)
		on = 0;
	if (port->disable == !on)
		return 0;
	port->disable = !on;
	mask = esw_get_port_disable(bridge_esw) & ~BIT(bridge_port[socket]);
	esw_set_port_disable(bridge_esw, on ? mask : mask | BIT(bridge_port[socket]));
	return on ? port_negotiate(socket) : 0;
}

static int port_mode(int socket, u32 mode)
{
	u32 speed = mode & 0x0f, old = bridge_mode[socket];
	int ret;

	if (speed > SWAPI_LINK_SPEED_MODE_FORCE_10_HD &&
	    speed != SWAPI_LINK_SPEED_MODE_FORCE_POWER_OFF)
		return -EINVAL;
	if (old == mode)
		return 0;
	bridge_mode[socket] = mode;
	if (speed == SWAPI_LINK_SPEED_MODE_FORCE_POWER_OFF)
		return port_power(socket, 0);
	/* Leaving "power off" turns the port on; otherwise rc owns the power state. */
	if ((old & 0x0f) == SWAPI_LINK_SPEED_MODE_FORCE_POWER_OFF)
		ret = port_power(socket, 1);
	else if (bridge_esw->ports[bridge_port[socket]].disable)
		ret = 0;
	else
		ret = port_negotiate(socket);
	if (ret)
		bridge_mode[socket] = old;
	return ret;
}

static int ports_power(u32 sockets, int on)
{
	int i, ret = 0;

	for (i = 0; i < bridge_sockets; i++)
		if (sockets & BIT(i))
			ret = port_power(i, on) ? : ret;
	return ret;
}

static void set_leds(u32 mode)
{
	int i;

	for (i = 0; i < bridge_sockets; i++) {
		struct esw_port *port = &bridge_esw->ports[bridge_port[i]];

		port->led = mode == SWAPI_LED_OFF ? LED_OFF : RT305X_ESW_LED_LINKACT;
		esw_w32(bridge_esw, port->led, RT305X_ESW_REG_P0LED + 4 * bridge_port[i]);
	}
}

static long bridge_ioctl(struct file *file, unsigned int request, unsigned long argument)
{
	void __user *user = (void __user *)argument;
	u32 parameter = request >> MTK_ESW_IOCTL_CMD_LENGTH_BITS;
	u32 value = 0;
	int socket, wan, ret = 0, answer = 0;

	mutex_lock(&bridge_esw->swdev.sw_mutex);
	socket = resolve(parameter);
	switch (request & ((1u << MTK_ESW_IOCTL_CMD_LENGTH_BITS) - 1)) {
	case MTK_ESW_IOCTL_STATUS_LINK_PORT:
		value = socket < 0 ? 0 : link_up(socket);
		answer = 1;
		break;
	case MTK_ESW_IOCTL_STATUS_LINK_PORTS_WAN:
		value = group_link(1);
		answer = 1;
		break;
	case MTK_ESW_IOCTL_STATUS_LINK_PORTS_LAN:
		value = group_link(0);
		answer = 1;
		break;
	case MTK_ESW_IOCTL_STATUS_LINK_CHANGED:
		value = link_changed();
		answer = 1;
		break;
	case MTK_ESW_IOCTL_STATUS_SPEED_PORT:
		value = socket < 0 ? 0 : speed_status(socket);
		answer = 1;
		break;
	case MTK_ESW_IOCTL_VLAN_PVID_WAN_GET:
		value = VID_WAN;
		answer = 1;
		break;
#ifdef MTK_ESW_IOCTL_WAN_PORT_X_GET
	case MTK_ESW_IOCTL_WAN_PORT_X_GET:
		wan = wan_socket();
		value = bridge_port[wan < 0 ? 0 : wan];
		answer = 1;
		break;
#endif
	case MTK_ESW_IOCTL_STATUS_MIB_PORT:
		if (socket < 0) {
			ret = socket;
			break;
		}
		count(socket);
		if (copy_to_user(user, &bridge_count[socket].total,
				 sizeof(bridge_count[socket].total)))
			ret = -EFAULT;
		break;
	case MTK_ESW_IOCTL_PORTS_POWER:
		ret = get_user(value, (u32 __user *)user) ? : ports_power(value, parameter);
		break;
	case MTK_ESW_IOCTL_PORTS_WAN_LAN_POWER:
		wan = wan_socket();
		if (get_user(value, (u32 __user *)user))
			ret = -EFAULT;
		else if (value)
			ret = wan < 0 ? 0 : ports_power(BIT(wan), parameter);
		else
			ret = ports_power(~(wan < 0 ? 0 : BIT(wan)), parameter);
		break;
	case MTK_ESW_IOCTL_SPEED_PORT:
		/* The mode belongs to the socket, wherever the WAN role is. */
		if (parameter >= bridge_sockets)
			ret = -EINVAL;
		else
			ret = get_user(value, (u32 __user *)user) ? : port_mode(parameter, value);
		break;
	case MTK_ESW_IOCTL_LED_MODE:
		ret = get_user(value, (u32 __user *)user);
		if (!ret)
			set_leds(value);
		break;
	default:
		/* No octet counters, jumbo frames, rate based storm control or MAC table reset. */
		ret = -EOPNOTSUPP;
	}
	if (answer)
		ret = put_user(value, (u32 __user *)user);
	mutex_unlock(&bridge_esw->swdev.sw_mutex);
	return ret;
}

static const struct file_operations bridge_fops = {
	.owner = THIS_MODULE,
	.unlocked_ioctl = bridge_ioctl,
};

/* Keep WAN and LAN apart from the start; this is mode 0 of mimini-switch-plan. */
static void default_vlans(void)
{
	u32 lan = 0;
	int i;

	for (i = 0; i < bridge_sockets; i++) {
		struct esw_port *port = &bridge_esw->ports[bridge_port[i]];

		port->untag = 1;
		port->pvid = i ? VID_LAN : VID_WAN;
		if (i)
			lan |= BIT(bridge_port[i]);
	}
	bridge_esw->ports[PORT_CPU].untag = 0;
	bridge_esw->vlans[0].vid = VID_LAN;
	bridge_esw->vlans[0].ports = lan | BIT(PORT_CPU);
	bridge_esw->vlans[1].vid = VID_WAN;
	bridge_esw->vlans[1].ports = BIT(bridge_port[0]) | BIT(PORT_CPU);
	bridge_esw->global_vlan_enable = 1;
}

/*
 * The frame engine calls this after it has reset itself. That reset clears the
 * switch as well, so the switch has to be set up again before anyone uses it.
 */
int mt7628_esw_start(struct device_node *node)
{
	struct platform_device *pdev = of_find_device_by_node(node);
	int ret, sockets;

	if (!pdev)
		return -ENODEV;
	bridge_esw = platform_get_drvdata(pdev);
	put_device(&pdev->dev);
	if (!bridge_esw)
		return -ENODEV;

	sockets = of_property_count_u32_elems(node, "padavan,ports");
	if (sockets < 1 || sockets > SOCKETS_MAX) {
		dev_err(bridge_esw->dev, "no padavan,ports: rc cannot see the cables\n");
		return -EINVAL;
	}
	ret = of_property_read_u32_array(node, "padavan,ports", bridge_port, sockets);
	if (ret)
		return ret;
	for (ret = 0; ret < sockets; ret++)
		if (bridge_port[ret] >= RT305X_ESW_NUM_LEDS)
			return -EINVAL;
	bridge_sockets = sockets;

	mutex_lock(&bridge_esw->swdev.sw_mutex);
	default_vlans();
	esw_hw_init(bridge_esw);
	mutex_unlock(&bridge_esw->swdev.sw_mutex);

	ret = register_chrdev(MTK_ESW_DEVMAJOR, MTK_ESW_DEVNAME, &bridge_fops);
	if (ret < 0)
		dev_err(bridge_esw->dev, "cannot register %s: %d\n", MTK_ESW_DEVPATH, ret);
	return ret < 0 ? ret : 0;
}
