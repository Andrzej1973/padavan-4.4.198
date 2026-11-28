#ifndef MIMINI_ETHERNET_PLAN_H
#define MIMINI_ETHERNET_PLAN_H

#include <stdint.h>

struct mimini_ethernet_plan {
    uint32_t wan, lan;
};

/* Logical order: original WAN, LAN1, LAN2. Physical IDs must come from
 * the verified board mapping. CPU membership is resolved by the driver. */
static inline int mimini_ethernet_plan(const unsigned ports[3], unsigned wan,
                                      int repeater, struct mimini_ethernet_plan *out)
{
    uint32_t all = 0;
    unsigned i;

    if (!out)
        return 0;
    out->wan = out->lan = 0;
    if (!ports || wan >= 3 || (repeater != 0 && repeater != 1))
        return 0;
    for (i = 0; i < 3; ++i) {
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
    return 1;
}

#endif
