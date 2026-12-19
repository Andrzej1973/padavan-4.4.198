#ifndef MIMINI_UPLINK_POLICY_H
#define MIMINI_UPLINK_POLICY_H

/* Automatic 2.4/5 GHz uplink selection for the Mi Mini repeater.
 *
 * Both APCLI interfaces stay associated; WAN uses the active one. The
 * caller observes association, signal and gateway reachability once per
 * check and applies a MIMINI_SWITCH decision by restarting WAN on the
 * returned band. Times are monotonic seconds. */

#include "mimini-repeater-plan.h"

#define MIMINI_RSSI_UNKNOWN (-1000)

struct mimini_uplink_params {
    unsigned fail_checks;     /* consecutive failed checks before failover */
    unsigned recover_checks;  /* consecutive good checks of the preferred band before return */
    unsigned long min_dwell;  /* seconds on a band before returning to the preferred one */
    unsigned long verify_timeout; /* seconds for a new uplink to reach its gateway */
    unsigned long backoff_initial, backoff_max; /* hold after a failed switch */
    int rssi_failover_min;    /* dBm a standby band needs to take over */
    int rssi_return_min;      /* dBm the preferred band needs before a return */
};

struct mimini_uplink_obs {
    int associated[3];        /* indexed by enum mimini_band */
    int rssi[3];              /* dBm or MIMINI_RSSI_UNKNOWN */
    int gateway_ok;           /* the active uplink reached its gateway in this check */
};

enum mimini_uplink_phase { MIMINI_STEADY, MIMINI_VERIFYING };

struct mimini_uplink_state {
    enum mimini_band preferred, active, previous;
    enum mimini_uplink_phase phase;
    unsigned long switched_at, verify_until, hold_until, backoff;
    unsigned bad, preferred_good;
};

enum mimini_uplink_action { MIMINI_STAY, MIMINI_SWITCH };

struct mimini_uplink_decision {
    enum mimini_uplink_action action;
    enum mimini_band band;
    const char *reason;
};

static inline void mimini_uplink_defaults(struct mimini_uplink_params *p)
{
    p->fail_checks = 3;
    p->recover_checks = 12;
    p->min_dwell = 300;
    p->verify_timeout = 60;
    p->backoff_initial = 60;
    p->backoff_max = 960;
    p->rssi_failover_min = -85;
    p->rssi_return_min = -72;
}

static inline enum mimini_band mimini_uplink_other(enum mimini_band band)
{
    return mimini_repeater_ap_band(band);
}

/* Returns 0 for an invalid band pair. */
static inline int mimini_uplink_init(struct mimini_uplink_state *s,
    const struct mimini_uplink_params *p, enum mimini_band preferred,
    enum mimini_band active, unsigned long now)
{
    if (mimini_uplink_other(preferred) == MIMINI_NO_BAND ||
        mimini_uplink_other(active) == MIMINI_NO_BAND)
        return 0;
    s->preferred = preferred;
    s->active = active;
    s->previous = mimini_uplink_other(active);
    s->phase = MIMINI_STEADY;
    s->switched_at = now;
    s->verify_until = now;
    s->hold_until = now;
    s->backoff = p->backoff_initial;
    s->bad = 0;
    s->preferred_good = 0;
    return 1;
}

static inline int mimini_uplink_usable(const struct mimini_uplink_obs *o,
    enum mimini_band band, int rssi_min)
{
    if (mimini_uplink_other(band) == MIMINI_NO_BAND || !o->associated[band])
        return 0;
    return o->rssi[band] == MIMINI_RSSI_UNKNOWN || o->rssi[band] >= rssi_min;
}

static inline struct mimini_uplink_decision mimini_uplink_switch(
    struct mimini_uplink_state *s, const struct mimini_uplink_params *p,
    enum mimini_band band, unsigned long now, int verify, const char *reason)
{
    struct mimini_uplink_decision d = { MIMINI_SWITCH, band, reason };

    s->previous = s->active;
    s->active = band;
    s->switched_at = now;
    s->phase = verify ? MIMINI_VERIFYING : MIMINI_STEADY;
    s->verify_until = now + p->verify_timeout;
    s->bad = 0;
    s->preferred_good = 0;
    return d;
}

static inline struct mimini_uplink_decision mimini_uplink_step(
    struct mimini_uplink_state *s, const struct mimini_uplink_params *p,
    const struct mimini_uplink_obs *o, unsigned long now)
{
    struct mimini_uplink_decision d = { MIMINI_STAY, s->active, "steady" };
    enum mimini_band other = mimini_uplink_other(s->active);
    int active_ok = o->associated[s->active] && o->gateway_ok;

    if (s->phase == MIMINI_VERIFYING) {
        unsigned long hold = s->backoff;

        if (active_ok) {
            s->phase = MIMINI_STEADY;
            s->backoff = p->backoff_initial;
            s->bad = 0;
            d.reason = "verified";
            return d;
        }
        if (now < s->verify_until) {
            d.reason = "verifying";
            return d;
        }
        /* The new uplink never reached its gateway: hold further switches
         * and double the next hold, so two bad bands cannot flap. */
        s->backoff = s->backoff * 2 > p->backoff_max ? p->backoff_max : s->backoff * 2;
        s->hold_until = now + hold;
        s->phase = MIMINI_STEADY;
        s->bad = 0;
        s->preferred_good = 0;
        if (mimini_uplink_usable(o, s->previous, p->rssi_failover_min))
            return mimini_uplink_switch(s, p, s->previous, now, 0,
                                        "verification failed, reverting");
        d.reason = "verification failed, no standby";
        return d;
    }

    s->bad = active_ok ? 0 : s->bad + 1;
    if (other == s->preferred && mimini_uplink_usable(o, other, p->rssi_return_min))
        s->preferred_good++;
    else
        s->preferred_good = 0;

    if (now < s->hold_until) {
        d.reason = "holding after a failed switch";
        return d;
    }
    if (s->bad >= p->fail_checks &&
        mimini_uplink_usable(o, other, p->rssi_failover_min))
        return mimini_uplink_switch(s, p, other, now, 1, "failover");
    if (s->active != s->preferred && s->preferred_good >= p->recover_checks &&
        now - s->switched_at >= p->min_dwell)
        return mimini_uplink_switch(s, p, s->preferred, now, 1,
                                    "return to preferred band");
    if (!active_ok)
        d.reason = "active uplink failing";
    return d;
}

#endif
