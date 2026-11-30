#include <string.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <linux/wireless.h>
#include <linux/if_arp.h>

#include "mimini-repeater-plan.h"

/* fd is the caller's wireless ioctl socket. The caller supplies the
 * board-selected APCLI name and owns association attempt tracking. */
enum mimini_band mimini_query_apcli(int fd, const char *ifname,
                                   enum mimini_band band)
{
    struct iwreq request = {0};
    size_t length;

    if (!ifname || (band != MIMINI_2G && band != MIMINI_5G))
        return MIMINI_NO_BAND;
    length = strlen(ifname);
    if (!length || length >= sizeof(request.ifr_name))
        return MIMINI_NO_BAND;
    memcpy(request.ifr_name, ifname, length + 1);
    if (ioctl(fd, SIOCGIWAP, &request) < 0 ||
        request.u.ap_addr.sa_family != ARPHRD_ETHER)
        return MIMINI_NO_BAND;
    return mimini_observe_band(
        band, 0, (const unsigned char *)request.u.ap_addr.sa_data);
}
