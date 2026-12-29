#include <assert.h>
#include <unistd.h>

#include "mimini-apcli-observe.c"

int main(void)
{
    const unsigned char none[6] = {0};
    const unsigned char peer[6] = {2, 0, 0, 0, 0, 1};
    const unsigned char group[6] = {1, 0, 0, 0, 0, 1};
    struct mimini_repeater_plan plan;
    int fd = socket(AF_INET, SOCK_DGRAM, 0);

    assert(fd >= 0);
    assert(mimini_query_apcli(fd, "no-mimini-apcli", MIMINI_5G) == MIMINI_NO_BAND);
    assert(close(fd) == 0);
    assert(mimini_observe_band(MIMINI_2G, 0, none) == MIMINI_NO_BAND);
    assert(mimini_observe_band(MIMINI_5G, 0, group) == MIMINI_NO_BAND);
    assert(mimini_observe_band(MIMINI_5G, -1, peer) == MIMINI_NO_BAND);

    plan = mimini_plan(MIMINI_ROUTER, MIMINI_5G, MIMINI_5G);
    assert(plan.uplink == MIMINI_NO_BAND && plan.ap == MIMINI_NO_BAND);
    plan = mimini_plan(MIMINI_REPEATER, MIMINI_5G, MIMINI_2G);
    assert(plan.uplink == MIMINI_NO_BAND && plan.ap == MIMINI_NO_BAND);
    plan = mimini_plan(MIMINI_REPEATER, MIMINI_5G,
                       mimini_observe_band(MIMINI_5G, 0, peer));
    assert(plan.uplink == MIMINI_5G && plan.ap == MIMINI_2G);
    plan = mimini_plan(MIMINI_REPEATER, MIMINI_NO_BAND,
                       mimini_observe_band(MIMINI_2G, 0, peer));
    assert(plan.uplink == MIMINI_2G && plan.ap == MIMINI_5G);
    return 0;
}
