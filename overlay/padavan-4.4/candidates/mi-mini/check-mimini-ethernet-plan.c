#include <assert.h>
#include "mimini-ethernet-plan.h"

int main(void)
{
    const unsigned ports[] = {4, 1, 0};
    const unsigned duplicate[] = {4, 4, 0};
    struct mimini_ethernet_plan plan;
    unsigned selection;

    for (selection = 0; selection < 3; ++selection) {
        assert(mimini_ethernet_plan(ports, selection, 0, &plan));
        assert(plan.wan == (UINT32_C(1) << ports[selection]));
        assert(plan.lan == (UINT32_C(19) & ~plan.wan));
        assert(mimini_ethernet_plan(ports, selection, 1, &plan));
        assert(plan.wan == 0 && plan.lan == 19);
    }
    assert(!mimini_ethernet_plan(ports, 3, 0, &plan));
    assert(!mimini_ethernet_plan(duplicate, 0, 0, &plan));
    return 0;
}
