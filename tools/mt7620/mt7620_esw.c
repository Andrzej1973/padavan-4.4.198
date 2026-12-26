/*
 * /dev/mtk_esw for the MT7620 built-in switch.
 *
 * Padavan's rc and httpd ask this device for cable, speed and traffic state.
 * The vendor RAETH driver provides it on MT7621. The MT7620 boards use the
 * LEDE frame engine with swconfig, which had no such device, so rc always saw
 * the WAN cable as disconnected.
 *
 * VLANs belong to swconfig: requests that would change them, and options that
 * this driver cannot set, return -EOPNOTSUPP.
 *
 * The gsw node lists the switch ports of the sockets: padavan,ports = <WAN LAN1 LAN2 ...>.
 *
 * Counter layout: Padavan 3.4 raeth/ra_esw_base.c for CONFIG_RALINK_MT7620.
 *
 * This program is free software; you can redistribute it and/or modify it
 * under the terms of the GNU General Public License version 2.
 */
#include <linux/delay.h>
#include <linux/fs.h>
#include <linux/kernel.h>
#include <linux/mii.h>
#include <linux/module.h>
#include <linux/mutex.h>
#include <linux/of.h>
#include <linux/phy.h>
#include <linux/uaccess.h>

#include "mtk_eth_soc.h"
#include "gsw_mt7620.h"
#include "mt7530.h"
#include "../raeth/mtk_esw/ioctl.h"

#define SOCKETS_MAX	6
#define VID_WAN		2
#define REG_ATC		0x0080
#define REG_PPBV1(x)	(0x2014 + 0x100 * (x))
#define REG_BSR(x)	(0x201c + 0x100 * (x))
#define REG_MIB(x, reg)	(MT7620_MIB_COUNTER_BASE_PORT + MT7620_MIB_COUNTER_PORT_OFFSET * (x) + (reg))

/* The layout that rc and httpd use with CONFIG_RALINK_MT7620. */
struct esw_mib_counters {
	u64 tx_good_octets;
	u32 tx_good_frames;
	u32 tx_bad_octets;
	u32 tx_bad_frames;
	u32 tx_drop_frames;
	u64 rx_good_octets;
	u32 rx_good_frames;
	u32 rx_bad_octets;
	u32 rx_bad_frames;
	u32 rx_drop_filter;
	u32 rx_drop_err;
};

enum { TX_GOOD, TX_BAD, TX_DROP, RX_GOOD, RX_BAD, RX_FILTER, RX_ERR, FRAMES };

static DEFINE_MUTEX(esw_mutex);
static atomic_t esw_link_event = ATOMIC_INIT(1);
static struct fe_priv *esw_fe;
static u32 esw_port[SOCKETS_MAX];
static int esw_sockets;
static u32 esw_mode[SOCKETS_MAX];
static int esw_eee = -1;
/* The hardware counts frames in 16 bits and octets in 32. */
static struct {
	u16 last[FRAMES];
	u32 frames[FRAMES];
	u32 last_tx, last_rx;
	u64 tx, rx;
} esw_count[SOCKETS_MAX];

static struct mt7620_gsw *esw_gsw(void)
{
	return esw_fe->soc->swpriv;
}

static u32 esw_r32(u32 reg)
{
	return mtk_switch_r32(esw_gsw(), reg);
}

/* The socket with the WAN role; -1 in access point and repeater modes. */
static int wan_socket(void)
{
	int i;

	/* The low 12 bits are the default VLAN id. */
	for (i = 0; i < esw_sockets; i++)
		if ((esw_r32(REG_PPBV1(esw_port[i])) & 0xfff) == VID_WAN)
			return i;
	return -1;
}

/* Socket 0 is the logical WAN: it follows the socket that swconfig selected. */
static int resolve(u32 socket)
{
	int wan;

	if (socket >= esw_sockets)
		return -EINVAL;
	if (socket != SWAPI_PORT_WAN)
		return socket;
	wan = wan_socket();
	return wan < 0 ? 0 : wan;
}

static u32 port_status(int socket)
{
	return esw_r32(GSW_REG_PORT_STATUS(esw_port[socket]));
}

static u32 speed_status(int socket)
{
	u32 pmsr = port_status(socket);

	if (!(pmsr & 1))
		return 0;
	return 1 << 16 | (pmsr >> 6 & 3) << 11 | (pmsr >> 5 & 1) << 10 |
	       (pmsr >> 4 & 1) << 9 | (pmsr >> 1 & 1) << 8 | (pmsr >> 2 & 3);
}

static u32 group_link(int want_wan)
{
	int i, wan = wan_socket();

	for (i = 0; i < esw_sockets; i++)
		if ((i == wan) == want_wan && (port_status(i) & 1))
			return 1;
	return 0;
}

static void count(int socket)
{
	u32 port = esw_port[socket], value;
	u32 tx = esw_r32(REG_MIB(port, MT7620_MIB_STATS_PORT_TGPCN));
	u32 rx = esw_r32(REG_MIB(port, MT7620_MIB_STATS_PORT_RGPCN));
	const u16 now[FRAMES] = {
		[TX_GOOD] = tx, [TX_BAD] = tx >> 16,
		[TX_DROP] = esw_r32(REG_MIB(port, MT7620_MIB_STATS_PORT_TEPCN)),
		[RX_GOOD] = rx, [RX_BAD] = rx >> 16,
		[RX_FILTER] = esw_r32(REG_MIB(port, MT7620_MIB_STATS_PORT_REPC2N)),
		[RX_ERR] = esw_r32(REG_MIB(port, MT7620_MIB_STATS_PORT_REPC1N)) >> 16,
	};
	int i;

	for (i = 0; i < FRAMES; i++) {
		esw_count[socket].frames[i] += (u16)(now[i] - esw_count[socket].last[i]);
		esw_count[socket].last[i] = now[i];
	}
	value = esw_r32(REG_MIB(port, MT7620_MIB_STATS_PORT_TGOCN));
	esw_count[socket].tx += (u32)(value - esw_count[socket].last_tx);
	esw_count[socket].last_tx = value;
	value = esw_r32(REG_MIB(port, MT7620_MIB_STATS_PORT_RGOCN));
	esw_count[socket].rx += (u32)(value - esw_count[socket].last_rx);
	esw_count[socket].last_rx = value;
}

/* rc asks every two seconds, which also keeps the narrow counters from wrapping. */
static u32 link_changed(void)
{
	static u32 last = ~0u;
	u32 now = 0;
	int i, changed;

	for (i = 0; i < esw_sockets; i++) {
		count(i);
		now |= (port_status(i) & 1) << i;
	}
	changed = atomic_xchg(&esw_link_event, 0) || now != last;
	last = now;
	return changed;
}

/*
 * The boards leave the MDIO bus of the frame engine disabled, so there is no
 * mii_bus. After boot only this file, under esw_mutex, talks to the PHYs.
 */
static int phy_write_reg(int socket, u32 reg, u16 value)
{
	return _mt7620_mii_write(esw_gsw(), esw_port[socket], reg, value) ? -EIO : 0;
}

static int port_power(int socket, int on)
{
	u32 bmcr = _mt7620_mii_read(esw_gsw(), esw_port[socket], MII_BMCR);

	if (bmcr == 0xffff)
		return -EIO;
	if ((esw_mode[socket] & 0x0f) == SWAPI_LINK_SPEED_MODE_FORCE_POWER_OFF)
		on = 0;
	if (!(bmcr & BMCR_PDOWN) == !!on)
		return 0;
	bmcr &= ~(BMCR_PDOWN | BMCR_ANRESTART);
	if (!on)
		bmcr |= BMCR_PDOWN;
	else if (bmcr & BMCR_ANENABLE)
		bmcr |= BMCR_ANRESTART;
	return phy_write_reg(socket, MII_BMCR, bmcr);
}

/* The built-in PHYs are 10/100; "1000FD" falls back to automatic. */
static int port_mode(int socket, u32 mode)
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
	u32 speed = mode & 0x0f;
	u16 advertise, bmcr;
	int ret;

	if (speed == SWAPI_LINK_SPEED_MODE_FORCE_POWER_OFF) {
		esw_mode[socket] = mode;
		return port_power(socket, 0);
	}
	if (speed >= ARRAY_SIZE(modes))
		return -EINVAL;
	if (esw_mode[socket] == mode)
		return 0;
	advertise = modes[speed].advertise | ADVERTISE_CSMA;
	if ((mode >> 8 & 3) == SWAPI_LINK_FLOW_CONTROL_TX_RX)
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
	if (!ret)
		esw_mode[socket] = mode;
	return ret;
}

static int ports_power(u32 sockets, int on)
{
	int i, ret = 0;

	for (i = 0; i < esw_sockets; i++)
		if (sockets & BIT(i))
			ret = port_power(i, on) ? : ret;
	return ret;
}

/* The PHYs take the setting only without a link, so the cables blink once. */
static void set_eee(int on)
{
	struct mt7620_gsw *gsw = esw_gsw();
	bool up[SOCKETS_MAX];
	int i;

	if (esw_eee == on)
		return;
	esw_eee = on;
	for (i = 0; i < esw_sockets; i++) {
		u32 bmcr = _mt7620_mii_read(gsw, esw_port[i], MII_BMCR);

		up[i] = !(bmcr & BMCR_PDOWN);
		if (up[i])
			phy_write_reg(i, MII_BMCR, bmcr | BMCR_PDOWN);
	}
	msleep(100);
	/* Local PHY page 3, then back to page 0. */
	_mt7620_mii_write(gsw, 1, 31, 0xb000);
	for (i = 0; i < esw_sockets; i++)
		phy_write_reg(i, 17, on ? 0x0002 : 0);
	_mt7620_mii_write(gsw, 1, 31, 0x8000);
	for (i = 0; i < esw_sockets; i++)
		if (up[i])
			port_power(i, 1);
}

/* Broadcast frames above the rate are dropped; 0 and 1024 mean no limit. */
static void set_storm(u32 mbps)
{
	u32 value = 0;
	int i;

	if (mbps && mbps < 1024) {
		u32 shift = mbps > 0xff ? 2 : 0;
		u32 fast = min_t(u32, mbps, 90) >> shift;
		u32 slow = min_t(u32, mbps, 9) >> shift;

		/* Rate mode, broadcast, unit of 1 or 4 Mbit/s; limits for 1000, 100 and 10 Mbit/s. */
		value = BIT(31) | BIT(30) | (shift ? 3 : 2) << 24 |
			min_t(u32, mbps >> shift, 0xff) << 16 | fast << 8 | slow;
	}
	for (i = 0; i < esw_sockets; i++)
		mtk_switch_w32(esw_gsw(), value, REG_BSR(esw_port[i]));
}

static void set_leds(u32 mode)
{
	u32 value = esw_r32(GSW_REG_GPC1) & ~0xc000;

	mtk_switch_w32(esw_gsw(), mode == SWAPI_LED_OFF ? value | 0xc000 : value, GSW_REG_GPC1);
}

static long esw_ioctl(struct file *file, unsigned int request, unsigned long argument)
{
	void __user *user = (void __user *)argument;
	u32 parameter = request >> MTK_ESW_IOCTL_CMD_LENGTH_BITS;
	u32 value = 0;
	int socket, wan, ret = 0, answer = 0;

	mutex_lock(&esw_mutex);
	socket = resolve(parameter);
	switch (request & ((1u << MTK_ESW_IOCTL_CMD_LENGTH_BITS) - 1)) {
	case MTK_ESW_IOCTL_STATUS_LINK_PORT:
		value = socket < 0 ? 0 : port_status(socket) & 1;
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
		value = esw_port[wan < 0 ? 0 : wan];
		answer = 1;
		break;
#endif
	case MTK_ESW_IOCTL_STATUS_BYTES_PORT: {
		port_bytes_t bytes;

		if (socket < 0) {
			ret = socket;
			break;
		}
		count(socket);
		bytes.RX = esw_count[socket].rx;
		bytes.TX = esw_count[socket].tx;
		if (copy_to_user(user, &bytes, sizeof(bytes)))
			ret = -EFAULT;
		break;
	}
	case MTK_ESW_IOCTL_STATUS_MIB_PORT: {
		struct esw_mib_counters mib = { 0 };
		const u32 *frames;

		if (socket < 0) {
			ret = socket;
			break;
		}
		count(socket);
		frames = esw_count[socket].frames;
		mib.tx_good_octets = esw_count[socket].tx;
		mib.rx_good_octets = esw_count[socket].rx;
		mib.tx_bad_octets = esw_r32(REG_MIB(esw_port[socket], MT7620_MIB_STATS_PORT_TBOCN));
		mib.rx_bad_octets = esw_r32(REG_MIB(esw_port[socket], MT7620_MIB_STATS_PORT_RBOCN));
		mib.tx_good_frames = frames[TX_GOOD];
		mib.tx_bad_frames = frames[TX_BAD];
		mib.tx_drop_frames = frames[TX_DROP];
		mib.rx_good_frames = frames[RX_GOOD];
		mib.rx_bad_frames = frames[RX_BAD];
		mib.rx_drop_filter = frames[RX_FILTER];
		mib.rx_drop_err = frames[RX_ERR];
		if (copy_to_user(user, &mib, sizeof(mib)))
			ret = -EFAULT;
		break;
	}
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
		if (parameter >= esw_sockets)
			ret = -EINVAL;
		else
			ret = get_user(value, (u32 __user *)user) ? : port_mode(parameter, value);
		break;
	case MTK_ESW_IOCTL_STORM_BROADCAST:
		ret = get_user(value, (u32 __user *)user);
		if (!ret)
			set_storm(value);
		break;
	case MTK_ESW_IOCTL_EEE_LPI:
		ret = get_user(value, (u32 __user *)user);
		if (!ret)
			set_eee(!!value);
		break;
	case MTK_ESW_IOCTL_LED_MODE:
		ret = get_user(value, (u32 __user *)user);
		if (!ret)
			set_leds(value);
		break;
	case MTK_ESW_IOCTL_MAC_TABLE_CLEAR:
		mtk_switch_w32(esw_gsw(), 0x8002, REG_ATC);
		break;
	default:
		ret = -EOPNOTSUPP;
	}
	if (answer)
		ret = put_user(value, (u32 __user *)user);
	mutex_unlock(&esw_mutex);
	return ret;
}

static const struct file_operations esw_fops = {
	.owner = THIS_MODULE,
	.unlocked_ioctl = esw_ioctl,
};

/* Called from the switch interrupt. */
void mt7620_esw_link_event(void)
{
	atomic_set(&esw_link_event, 1);
}

/* Called once, after swconfig is ready. */
int mt7620_esw_init(struct fe_priv *priv)
{
	int ret, sockets;

	sockets = of_property_count_u32_elems(priv->switch_np, "padavan,ports");
	if (sockets < 1 || sockets > SOCKETS_MAX) {
		dev_warn(priv->device, "no padavan,ports: rc cannot see the cables\n");
		return -EINVAL;
	}
	ret = of_property_read_u32_array(priv->switch_np, "padavan,ports", esw_port, sockets);
	if (ret)
		return ret;
	esw_fe = priv;
	esw_sockets = sockets;
	ret = register_chrdev(MTK_ESW_DEVMAJOR, MTK_ESW_DEVNAME, &esw_fops);
	if (ret < 0)
		dev_err(priv->device, "cannot register %s: %d\n", MTK_ESW_DEVPATH, ret);
	return ret;
}
