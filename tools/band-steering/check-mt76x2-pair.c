/* Coordinator with two MT76X2-protocol radios (Mi Mini: MT7620A with the
 * transplanted MT7612E steering code on 2.4 GHz, MT7612E on 5 GHz).
 * The mocked drivers reply as the prepared legacy handler does: no interface
 * names, INF_STATUS_RSP_2G (7) / _5G (8), grant states 0/1 only, no heartbeat. */
#include "coordinator.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
struct queued { size_t radio; struct wr_band_request request; };
struct fixture {
    struct queued queue[2048]; unsigned count, cursor, disables[2], adds[2];
    uint8_t record[2];
};
static const struct wr_band_radio_config cfg[2] = {{WR_MT76X2, "ra0", 2}, {WR_MT76X2, "rai0", 1}};
static int send_request(size_t radio, enum wr_band_protocol protocol,
                        const struct wr_band_request *r, void *ctx)
{
    struct fixture *f = ctx;
    uint8_t bytes[80];
    assert(radio < 2 && protocol == WR_MT76X2 && f->count < 2048);
    /* Every request must exist in the legacy protocol; no mt76x3-only command. */
    assert(r->command != WR_HEARTBEAT && r->command != WR_DELETE);
    assert(wr_band_encode(protocol, r, bytes, sizeof(bytes)) == 32);
    f->queue[f->count].radio = radio; f->queue[f->count].request = *r; f->count++;
    if (r->command == WR_ADD) { f->record[radio] = 1; f->adds[radio]++; }
    if (r->command == WR_ENABLE && !r->enabled) f->disables[radio]++;
    return 0;
}
static void drain(struct wr_band_coordinator *c, struct fixture *f, uint64_t now)
{
    while (f->cursor < f->count) {
        struct queued q = f->queue[f->cursor++];
        struct wr_band_event e = {0};
        e.band = cfg[q.radio].band;
        if (q.request.command == WR_QUERY) {
            e.type = WR_EVENT_READY; e.ready = 1; e.action = q.radio ? 8 : 7;
        } else if (q.request.command == WR_ENABLE) {
            e.type = WR_EVENT_ENABLED; e.enabled = q.request.enabled;
        } else if (q.request.command == WR_GRANT_QUERY || q.request.command == WR_IDLE_QUERY) {
            e.type = q.request.command == WR_GRANT_QUERY ? WR_EVENT_GRANT : WR_EVENT_IDLE;
            e.cookie = q.request.cookie; e.table_index = q.request.table_index;
            memcpy(e.mac, q.request.mac, 6);
            if (e.type == WR_EVENT_GRANT) e.grant_state = f->record[q.radio];
        } else continue;
        assert(wr_band_coordinator_event(c, q.radio, &e, now) == 0);
    }
}
static void tick(struct wr_band_coordinator *c, struct fixture *f, uint64_t now)
{
    assert(wr_band_coordinator_tick(c, now) == 0); drain(c, f, now);
}
static void auth(struct wr_band_coordinator *c, size_t radio, uint8_t id, int8_t rssi, uint64_t now)
{
    struct wr_band_event e = {0};
    e.type = WR_EVENT_CLIENT; e.band = cfg[radio].band; e.mac[0] = 2; e.mac[5] = id;
    e.frame_type = 3; e.rssi_count = 1; e.rssi[0] = rssi;
    assert(wr_band_coordinator_event(c, radio, &e, now) == 0);
}
static void deleted(struct wr_band_coordinator *c, size_t radio, uint8_t id, uint64_t now)
{
    struct wr_band_event e = {0};
    e.type = WR_EVENT_DELETED; e.mac[0] = 2; e.mac[5] = id;
    assert(wr_band_coordinator_event(c, radio, &e, now) == 0);
}
int main(void)
{
    static struct wr_band_coordinator c; static struct fixture f;
    const struct wr_band_policy_config policy = {-70, 1500, 3000, 10000, 30000};
    struct wr_band_event wrong = {0};
    uint64_t status;
    assert(wr_band_coordinator_init(&c, cfg, &policy, 0, send_request, &f) == 0);
    tick(&c, &f, 0); assert(c.session.phase == WR_QUERYING);
    tick(&c, &f, 1); assert(c.session.phase == WR_ACTIVE);
    tick(&c, &f, 2);
    /* A 5 GHz status reply on the 2.4 GHz radio is not its readiness. */
    wrong.type = WR_EVENT_READY; wrong.ready = 1; wrong.action = 8; wrong.band = 2;
    status = c.session.last_status[0];
    assert(wr_band_coordinator_event(&c, 0, &wrong, 3) == 0 && c.session.last_status[0] == status);
    /* 2.4 GHz-only client: admitted on 2.4 GHz after the hold time. */
    auth(&c, 0, 1, -60, 3);
    tick(&c, &f, 1502); assert(!wr_band_grants_confirmed(&c.grants, 0));
    tick(&c, &f, 1503); assert(wr_band_grants_confirmed(&c.grants, 0) == 1);
    /* Dual-band client strong on 5 GHz: 5 GHz at once, 2.4 GHz only at fallback. */
    auth(&c, 1, 2, -60, 1504); auth(&c, 0, 2, -50, 1504);
    tick(&c, &f, 1505); assert(wr_band_grants_confirmed(&c.grants, 1) == 2);
    tick(&c, &f, 3004); assert(wr_band_grants_confirmed(&c.grants, 1) == 2);
    tick(&c, &f, 4504); assert(wr_band_grants_confirmed(&c.grants, 1) == 3);
    /* The 5 GHz legacy RSSI kick revokes 5 GHz and starts the cooldown. */
    f.record[1] = 0; deleted(&c, 1, 2, 4505);
    tick(&c, &f, 4505); assert(wr_band_grants_confirmed(&c.grants, 1) == 1);
    assert(c.policy.slots[1].block_5g_until == 4505 + 30000);
    /* A deleted 2.4 GHz entry is re-granted and never starts a cooldown. */
    f.record[0] = 0; deleted(&c, 0, 1, 4506);
    tick(&c, &f, 4506); assert(wr_band_grants_confirmed(&c.grants, 0) == 1);
    assert(c.policy.slots[0].block_5g_until == 0);
    /* Normal stop waits for both radio acknowledgements. */
    assert(wr_band_coordinator_stop(&c, 4507) == 0 && c.session.phase == WR_STOPPING);
    drain(&c, &f, 4507); assert(c.session.phase == WR_STOPPED);
    assert(f.disables[0] == 1 && f.disables[1] == 1 && f.adds[0] >= 2 && f.adds[1] == 1);
    puts("PASS: two MT76X2-protocol radios: handshake by band, 2.4 GHz hold, 5 GHz preference and fallback, "
         "5 GHz-only kick cooldown, 2.4 GHz re-grant, acknowledged stop; mocked legacy driver transport");
    return 0;
}
