#include <assert.h>
#include "mimini-ethernet-plan.h"

int main(void)
{
    const unsigned ports[] = {4, 1, 0};
    const unsigned five[] = {0, 1, 2, 3, 4};
    const unsigned duplicate[] = {4, 4, 0};
    struct mimini_ethernet_plan plan;
    unsigned selection;
    struct r1cm_switch_vlan vlan[2];

    for (selection = 0; selection < 3; ++selection) {
        unsigned used = selection ? 3U : 19U; /* a replaced WAN socket (port 4) is isolated */
        assert(r1cm_ethernet_plan(selection, 0, &plan));
        assert(plan.wan == (UINT32_C(1) << ports[selection]));
        assert(plan.lan == (used & ~plan.wan));
        assert(r1cm_switch_plan(selection, 0, vlan));
        assert(vlan[0].untagged == plan.lan);
        assert(vlan[1].untagged == plan.wan);
        for (unsigned port = 0; port < 7; ++port) {
            unsigned bit = 1U << port;
            assert(r1cm_switch_pvid(vlan, port) ==
                   ((plan.wan & bit) ? 2 : (plan.lan & bit) ? 1 : 0));
        }
        assert((vlan[0].members & vlan[1].members) == (1U << 6));
        assert((vlan[0].members | vlan[1].members) == (used | (1U << 6)));
        assert(r1cm_ethernet_plan(selection, 1, &plan));
        assert(plan.wan == 0 && plan.lan == 19);
        assert(r1cm_switch_plan(selection, 1, vlan));
        assert(vlan[0].members == (19U | (1U << 6)));
        assert(vlan[0].untagged == 19U);
        for (unsigned port = 0; port < 7; ++port)
            assert(r1cm_switch_pvid(vlan, port) == !!(19U & (1U << port)));
        assert(vlan[1].members == 0 && vlan[1].untagged == 0);
    }
    assert(!mimini_ethernet_plan(ports, 3, 3, 0, &plan));
    assert(!mimini_ethernet_plan(duplicate, 3, 0, 0, &plan));
    for (selection = 0; selection < 5; ++selection) {
        assert(mimini_ethernet_plan(five, 5, selection, 0, &plan));
        assert(plan.wan == (1U << selection));
        assert(plan.lan == (30U & ~plan.wan)); /* port 0 is the replaced WAN socket */
        assert(mimini_ethernet_plan(five, 5, selection, 1, &plan));
        assert(plan.wan == 0 && plan.lan == 31U);
    }
    assert(!mimini_ethernet_plan(five, 5, 5, 0, &plan));
    assert(!r1cm_switch_plan(3, 0, vlan));
    assert(vlan[0].members == 0 && vlan[1].members == 0);
    return 0;
}
