#ifndef MIMINI_APCLI_OBSERVER_H
#define MIMINI_APCLI_OBSERVER_H

#include <linux/wireless.h>
#include <string.h>
#include <sys/ioctl.h>
#include "mimini-repeater-plan.h"

/* fd is the caller's wireless ioctl socket. Query only the APCLI
 * interface selected for the current association attempt. */
static inline enum mimini_band mimini_apcli_associated_band(
    int fd, const char *ifname, enum mimini_band band)
{
    struct iwreq request = {0};
    size_t length;

    if (fd < 0 || !ifname || (band != MIMINI_2G && band != MIMINI_5G))
        return MIMINI_NO_BAND;
    length = strlen(ifname);
    if (!length || length >= sizeof(request.ifr_name))
        return MIMINI_NO_BAND;
    memcpy(request.ifr_name, ifname, length + 1);
    if (ioctl(fd, SIOCGIWAP, &request) < 0)
        return MIMINI_NO_BAND;
    return mimini_observe_band(band, 0,
        (const unsigned char *)request.u.ap_addr.sa_data);
}

#endif
