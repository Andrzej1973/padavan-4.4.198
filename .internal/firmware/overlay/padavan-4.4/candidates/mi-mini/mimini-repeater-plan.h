#ifndef MIMINI_REPEATER_PLAN_H
#define MIMINI_REPEATER_PLAN_H

enum mimini_band { MIMINI_NO_BAND, MIMINI_2G, MIMINI_5G };
enum mimini_mode { MIMINI_ROUTER, MIMINI_REPEATER };

struct mimini_repeater_plan {
    enum mimini_band uplink;
    enum mimini_band ap;
};

/* Interpret a successful SIOCGIWAP result for the requested APCLI. */
static inline enum mimini_band mimini_observe_band(
    enum mimini_band band, int ioctl_result, const unsigned char bssid[6])
{
    unsigned int i;

    if (ioctl_result < 0 || !bssid ||
        (band != MIMINI_2G && band != MIMINI_5G) || (bssid[0] & 1))
        return MIMINI_NO_BAND;
    for (i = 0; i < 6; ++i)
        if (bssid[i])
            return band;
    return MIMINI_NO_BAND;
}

/* Select the opposite AP band only after the uplink band is known.
 * The caller owns scanning, association and the fallback management path. */
static inline enum mimini_band mimini_repeater_ap_band(enum mimini_band uplink)
{
    switch (uplink) {
    case MIMINI_2G:
        return MIMINI_5G;
    case MIMINI_5G:
        return MIMINI_2G;
    default:
        return MIMINI_NO_BAND;
    }
}

/* Router mode leaves stock radio settings to RC. Manual selection must
 * never fall back to the other station profile. Auto uses an observation
 * tied to the caller's current association attempt. */
static inline struct mimini_repeater_plan mimini_plan(
    enum mimini_mode mode, enum mimini_band requested, enum mimini_band associated)
{
    struct mimini_repeater_plan plan = { MIMINI_NO_BAND, MIMINI_NO_BAND };

    if (mode != MIMINI_REPEATER ||
        (requested != MIMINI_NO_BAND && requested != associated))
        return plan;
    plan.ap = mimini_repeater_ap_band(associated);
    if (plan.ap != MIMINI_NO_BAND)
        plan.uplink = associated;
    return plan;
}

#endif
