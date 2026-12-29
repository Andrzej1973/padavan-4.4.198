#ifndef MIMINI_ETHERNET_PLAN_H
#define MIMINI_ETHERNET_PLAN_H

#include <stdint.h>

struct mimini_ethernet_plan {
    uint32_t wan, lan;
};

/* Logical order: original WAN, LAN1, LAN2 and so on. Physical IDs must come from
 * the verified board mapping. CPU membership is resolved by the driver.
 * A replaced WAN socket is isolated, as on WR1200JS; a repeater uses all of them. */
static inline int mimini_ethernet_plan(const unsigned *ports, unsigned count,
                                      unsigned wan, int repeater,
                                      struct mimini_ethernet_plan *out)
{
    uint32_t all = 0;
    unsigned i;

    if (!out)
        return 0;
    out->wan = out->lan = 0;
    if (!ports || wan >= count || (repeater != 0 && repeater != 1))
        return 0;
    for (i = 0; i < count; ++i) {
        uint32_t bit;
        if (ports[i] >= 32)
            return 0;
        bit = UINT32_C(1) << ports[i];
        if (all & bit)
            return 0;
        all |= bit;
    }
    out->wan = repeater ? 0 : UINT32_C(1) << ports[wan];
    out->lan = all & ~out->wan;
    if (!repeater)
        out->lan &= ~(UINT32_C(1) << ports[0]);
    return 1;
}

/* Switch ports of WAN, LAN1, LAN2 and so on; the build passes the board's own list.
 * R1CM: Padavan 3.4 board profile and OpenWrt v24.10 ramips/mt7620
 * board.d/02_network. The CPU port is 6. */
#ifndef SOCKET_PORTS
#define SOCKET_PORTS 4, 1, 0
#endif
static inline int r1cm_ethernet_plan(unsigned wan, int repeater,
                                     struct mimini_ethernet_plan *out)
{
    static const unsigned ports[] = {SOCKET_PORTS};

    return mimini_ethernet_plan(ports, sizeof(ports) / sizeof(ports[0]), wan, repeater, out);
}

struct r1cm_switch_vlan {
    uint32_t members;
    uint32_t untagged;
};

/* The CPU trunk carries all active VLANs with tags. Each physical
 * connector belongs to exactly one VLAN and carries it untagged. */
static inline int r1cm_switch_plan(unsigned wan, int repeater,
                                   struct r1cm_switch_vlan out[2])
{
    const uint32_t cpu = UINT32_C(1) << 6;
    struct mimini_ethernet_plan ports;

    if (!out)
        return 0;
    out[0] = (struct r1cm_switch_vlan){0, 0};
    out[1] = (struct r1cm_switch_vlan){0, 0};
    if (!r1cm_ethernet_plan(wan, repeater, &ports))
        return 0;
    out[0] = (struct r1cm_switch_vlan){ports.lan | cpu, ports.lan};
    if (ports.wan)
        out[1] = (struct r1cm_switch_vlan){ports.wan | cpu, ports.wan};
    return 1;
}

/* swconfig expects the VLAN slot as the PVID setter argument on MT7620. */
static inline unsigned r1cm_switch_pvid(const struct r1cm_switch_vlan vlan[2],
                                       unsigned port)
{
    uint32_t bit;

    if (!vlan || port >= 32)
        return 0;
    bit = UINT32_C(1) << port;
    if (vlan[0].untagged & bit)
        return 1;
    if (vlan[1].untagged & bit)
        return 2;
    return 0;
}

#endif
