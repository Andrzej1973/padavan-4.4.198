#if defined(BOARD_WR1200JS)
#include "wr-devices/radio-query.h"
#include "wr-devices/radio-merge.h"
#include "wr-devices/rssi-collector.h"
#if defined(__mips__)
_Static_assert(sizeof(RT_802_11_MAC_TABLE)==1796,"WR station table must match the 64-client driver ABI");
#endif
static int wr_device_radio_ioctl(const char *interface, int command,
                                 struct iwreq *request, void *context)
{
    (void)context;
    return wl_ioctl(interface, command, request);
}
#ifdef WR_DEVICE_IOT_STATUS
extern int wr_device_iot_station_ip(const char *,char [16]);
int wr_device_print_iot_status(webs_t wp)
{
    struct wr_radio_snapshot radio;
    struct iwreq request;
    char ssid[33] = {0};
    FILE *carrier = fopen("/sys/class/net/ra2/carrier", "r");
    int online = carrier && fgetc(carrier) == '1';
    int bridged = access("/sys/class/net/br-iot/brif/ra2", F_OK) == 0;
    int ret;
    size_t i;
    if (carrier) fclose(carrier);
    if (!if_nametoindex("ra2")) return 0;
    ret = websWrite(wp, "\nIoT (ra2)\t: %s\n", online ? "UP" : "DOWN");
    ret += websWrite(wp, "Bridge\t\t: %s\n", bridged ? "br-iot" : "-");
    if (!online || !bridged) return ret;
    memset(&request, 0, sizeof(request));
    request.u.essid.pointer = ssid;
    request.u.essid.length = sizeof(ssid) - 1;
    if (wl_ioctl("ra2", SIOCGIWESSID, &request) >= 0 && ssid[0]) {
        ret += websWrite(wp, "SSID\t\t: ");
        for (i = 0; i < sizeof(ssid) - 1 && ssid[i]; i++) {
            unsigned char ch = (unsigned char)ssid[i];
            if (ch >= 32 && ch <= 126)
                ret += websWrite(wp, "&#%u;", (unsigned int)ch);
        }
        ret += websWrite(wp, "\n");
    }
    if (!wr_radio_query(IFNAME_2G_MAIN, nvram_wlan_get_int(0, "stream_rx"),
                        wr_device_radio_ioctl, NULL, &radio))
        return ret + websWrite(wp, "IoT Stations List: unavailable\n");
    ret += websWrite(wp, "IoT Stations List\n");
    for (i = 0; i < radio.count; i++) {
        const struct wr_radio_client *client = &radio.clients[i];
        char mac[18], ip[16];
        if (client->ap_index != 2) continue;
        snprintf(mac, sizeof(mac), "%02X:%02X:%02X:%02X:%02X:%02X",
                 client->mac[0], client->mac[1], client->mac[2],
                 client->mac[3], client->mac[4], client->mac[5]);
        ret += websWrite(wp, "%s\t%s\n", mac,
                         wr_device_iot_station_ip(mac,ip) ? ip : "-");
    }
    return ret;
}
#endif
void wr_device_collect_rssi(struct wr_rssi_collector *collector,unsigned long long now)
{
 const char *interfaces[2]={IFNAME_2G_MAIN,IFNAME_5G_MAIN};
 wr_rssi_collector_tick(collector,interfaces,wr_device_radio_ioctl,NULL,now);
}
int wr_device_collect_radio(struct wr_device_snapshot *networkmap)
{
    struct wr_radio_snapshot two, five;
    struct wr_device_joined_snapshot joined;
    int two_disabled = nvram_match("rt_radio_x", "0");
    int five_disabled = nvram_match("wl_radio_x", "0");
    if (!networkmap) return 0;
#if defined(USE_IWPRIV_RADIO_2G)
    two_disabled |= nvram_match("mlme_radio_rt", "0");
#endif
#if defined(USE_IWPRIV_RADIO_5G)
    five_disabled |= nvram_match("mlme_radio_wl", "0");
#endif
    memset(&two, 0, sizeof(two));
    memset(&five, 0, sizeof(five));
    if (!two_disabled && !wr_radio_query(IFNAME_2G_MAIN,
        nvram_wlan_get_int(0, "stream_rx"), wr_device_radio_ioctl, NULL, &two)) return 0;
    if (!five_disabled && !wr_radio_query(IFNAME_5G_MAIN,
        nvram_wlan_get_int(1, "stream_rx"), wr_device_radio_ioctl, NULL, &five)) return 0;
#if defined(BOARD_MT7615_DBDC)
    wr_radio_keep_band(&two, 2);   /* rax0, rax1 */
    wr_radio_keep_band(&five, 0);  /* ra0, ra1 */
#endif
    if (!wr_device_radio_merge(networkmap, &two, &five, &joined)) return 0;
    *networkmap = joined.networkmap;
    return 1;
}
#endif
