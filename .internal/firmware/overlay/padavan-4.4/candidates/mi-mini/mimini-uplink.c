/* Mi Mini automatic Wi-Fi uplink selection.
 *
 *   mimini-uplink run <preferred 2|5> <active 2|5>
 *   mimini-uplink status
 *
 * RC starts "run" at boot when the WAN page selects an automatic Wi-Fi
 * uplink. Both APCLI interfaces then hold their WISP profiles; this daemon
 * picks the one WAN uses. It switches by setting mimini_uplink_active and
 * asking RC for the stock full WAN restart. */

#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <syslog.h>
#include <time.h>
#include <unistd.h>
#include <arpa/inet.h>
#include <netinet/in.h>
#include <netinet/ip.h>
#include <netinet/ip_icmp.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>

#include "mimini-apcli-observe.c"
#include "mimini-uplink-policy.h"

/* Host tests override the paths and the RC process. */
#ifndef MIMINI_UPLINK_STATUS
#define MIMINI_UPLINK_STATUS "/tmp/mimini-uplink.status"
#endif
#ifndef MIMINI_UPLINK_LOCK
#define MIMINI_UPLINK_LOCK "/var/run/mimini-uplink.pid"
#endif
#ifndef MIMINI_NVRAM
#define MIMINI_NVRAM "/usr/sbin/nvram"
#endif
#ifndef MIMINI_RC_NOTIFY
#define MIMINI_RC_NOTIFY "/tmp/rc_notification"
#endif
#ifndef MIMINI_RC_INCOMPLETE
#define MIMINI_RC_INCOMPLETE "/tmp/rc_action_incomplete"
#endif
#ifndef MIMINI_PROC_ROUTE
#define MIMINI_PROC_ROUTE "/proc/net/route"
#endif
#ifndef MIMINI_RC_PID
#define MIMINI_RC_PID 1
#endif
/* RCN_RESTART_WAN in the SDK's notify_rc.h: RC runs full_restart_wan(). */
#define MIMINI_RC_RESTART_WAN "restart_whole_wan"
#define MIMINI_CHECK_INTERVAL 5

static const char *const mimini_ifname[3] = { NULL, "apcli0", "apclii0" };
static const char *const mimini_band_name[3] = { "none", "2.4", "5" };
static volatile sig_atomic_t mimini_stop;

static void mimini_on_signal(int sig)
{
    (void)sig;
    mimini_stop = 1;
}

static unsigned long mimini_now(void)
{
    struct timespec ts;

    if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0)
        return 0;
    return (unsigned long)ts.tv_sec;
}

static unsigned long mimini_now_ms(void)
{
    struct timespec ts;

    if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0)
        return 0;
    return (unsigned long)ts.tv_sec * 1000UL + (unsigned long)ts.tv_nsec / 1000000UL;
}

static enum mimini_band mimini_parse_band(const char *text)
{
    if (!strcmp(text, "2"))
        return MIMINI_2G;
    if (!strcmp(text, "5"))
        return MIMINI_5G;
    return MIMINI_NO_BAND;
}

/* Signal level in dBm, or MIMINI_RSSI_UNKNOWN when the driver gives none. */
static int mimini_query_rssi(int fd, const char *ifname)
{
    struct iwreq request;
    struct iw_statistics stats;
    size_t length = strlen(ifname);

    memset(&request, 0, sizeof(request));
    memset(&stats, 0, sizeof(stats));
    if (!length || length >= sizeof(request.ifr_name))
        return MIMINI_RSSI_UNKNOWN;
    memcpy(request.ifr_name, ifname, length + 1);
    request.u.data.pointer = &stats;
    request.u.data.length = sizeof(stats);
    request.u.data.flags = 1;
    if (ioctl(fd, SIOCGIWSTATS, &request) < 0 ||
        (stats.qual.updated & IW_QUAL_LEVEL_INVALID) ||
        !(stats.qual.updated & IW_QUAL_DBM))
        return MIMINI_RSSI_UNKNOWN;
    return (int)stats.qual.level - 256;
}

/* IPv4 default gateway on ifname from the kernel routing table. */
static int mimini_gateway(const char *ifname, struct in_addr *gateway)
{
    char line[256], name[32];
    unsigned long destination, gw, flags;
    FILE *routes = fopen(MIMINI_PROC_ROUTE, "r");
    int found = 0;

    if (!routes)
        return 0;
    if (!fgets(line, sizeof(line), routes)) {
        fclose(routes);
        return 0;
    }
    while (!found && fgets(line, sizeof(line), routes)) {
        if (sscanf(line, "%31s %lx %lx %lx", name, &destination, &gw, &flags) != 4)
            continue;
        if (!strcmp(name, ifname) && destination == 0 && (flags & 0x2) && gw) {
            gateway->s_addr = (in_addr_t)gw;
            found = 1;
        }
    }
    fclose(routes);
    return found;
}

static unsigned short mimini_checksum(const void *data, size_t length)
{
    const unsigned char *bytes = data;
    unsigned long sum = 0;
    size_t i;

    for (i = 0; i + 1 < length; i += 2)
        sum += (unsigned long)(bytes[i] << 8 | bytes[i + 1]);
    if (length & 1)
        sum += (unsigned long)bytes[length - 1] << 8;
    while (sum >> 16)
        sum = (sum & 0xffff) + (sum >> 16);
    return htons((unsigned short)~sum);
}

/* One ICMP echo to target, bound to ifname; 1 when it answers in time. */
static int mimini_ping(const char *ifname, struct in_addr target,
                       unsigned short sequence, int timeout_ms)
{
    struct sockaddr_in address;
    struct icmphdr request;
    unsigned char reply[256];
    unsigned short id = (unsigned short)(getpid() & 0xffff);
    unsigned long deadline;
    int fd, answered = 0;

    fd = socket(AF_INET, SOCK_RAW, IPPROTO_ICMP);
    if (fd < 0)
        return 0;
    if (setsockopt(fd, SOL_SOCKET, SO_BINDTODEVICE, ifname,
                   (socklen_t)(strlen(ifname) + 1)) != 0) {
        close(fd);
        return 0;
    }
    memset(&address, 0, sizeof(address));
    address.sin_family = AF_INET;
    address.sin_addr = target;
    memset(&request, 0, sizeof(request));
    request.type = ICMP_ECHO;
    request.un.echo.id = htons(id);
    request.un.echo.sequence = htons(sequence);
    request.checksum = mimini_checksum(&request, sizeof(request));
    if (sendto(fd, &request, sizeof(request), 0,
               (struct sockaddr *)&address, sizeof(address)) < 0) {
        close(fd);
        return 0;
    }
    deadline = mimini_now_ms() + (unsigned long)timeout_ms;
    while (!answered) {
        struct pollfd wait = { fd, POLLIN, 0 };
        struct sockaddr_in from;
        socklen_t from_length = sizeof(from);
        unsigned long now = mimini_now_ms();
        const struct iphdr *ip;
        const struct icmphdr *icmp;
        ssize_t received;
        size_t header;

        if (now >= deadline || poll(&wait, 1, (int)(deadline - now)) <= 0)
            break;
        received = recvfrom(fd, reply, sizeof(reply), 0,
                            (struct sockaddr *)&from, &from_length);
        if (received < (ssize_t)sizeof(struct iphdr))
            continue;
        ip = (const struct iphdr *)reply;
        header = (size_t)ip->ihl * 4;
        if (header < sizeof(struct iphdr) ||
            (size_t)received < header + sizeof(struct icmphdr) ||
            from.sin_addr.s_addr != target.s_addr)
            continue;
        icmp = (const struct icmphdr *)(reply + header);
        answered = icmp->type == ICMP_ECHOREPLY &&
                   ntohs(icmp->un.echo.id) == id &&
                   ntohs(icmp->un.echo.sequence) == sequence;
    }
    close(fd);
    return answered;
}

static void mimini_observe(int fd, enum mimini_band active, unsigned short *sequence,
                           struct mimini_uplink_obs *obs, int *has_gateway)
{
    struct in_addr gateway = { 0 };
    enum mimini_band band;
    int attempt;

    memset(obs, 0, sizeof(*obs));
    for (band = MIMINI_2G; band <= MIMINI_5G; ++band) {
        obs->associated[band] =
            mimini_query_apcli(fd, mimini_ifname[band], band) == band;
        obs->rssi[band] = obs->associated[band] ?
            mimini_query_rssi(fd, mimini_ifname[band]) : MIMINI_RSSI_UNKNOWN;
    }
    *has_gateway = obs->associated[active] && mimini_gateway(mimini_ifname[active], &gateway);
    for (attempt = 0; *has_gateway && attempt < 2 && !obs->gateway_ok; ++attempt)
        obs->gateway_ok = mimini_ping(mimini_ifname[active], gateway, ++*sequence, 2000);
}

static int mimini_run(const char *const argv[])
{
    pid_t child = fork();
    int status;

    if (child < 0)
        return -1;
    if (child == 0) {
        execv(argv[0], (char *const *)argv);
        _exit(127);
    }
    while (waitpid(child, &status, 0) < 0)
        if (errno != EINTR)
            return -1;
    return WIFEXITED(status) ? WEXITSTATUS(status) : -1;
}

static int mimini_touch(const char *dir, const char *name)
{
    char path[128];
    int fd;

    snprintf(path, sizeof(path), "%s/%s", dir, name);
    fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd < 0)
        return -1;
    close(fd);
    return 0;
}

/* Persist the band for RC, then request the stock full WAN restart. */
static int mimini_apply(enum mimini_band band)
{
    char setting[32];
    const char *nvram_set[] = { MIMINI_NVRAM, "set", setting, NULL };

    snprintf(setting, sizeof(setting), "mimini_uplink_active=%s",
             band == MIMINI_5G ? "5" : "2");
    if (mimini_run(nvram_set) != 0)
        return -1;
    if (mimini_touch(MIMINI_RC_INCOMPLETE, MIMINI_RC_RESTART_WAN) != 0 ||
        mimini_touch(MIMINI_RC_NOTIFY, MIMINI_RC_RESTART_WAN) != 0)
        return -1;
    return kill(MIMINI_RC_PID, SIGUSR1);
}

static void mimini_write_status(const struct mimini_uplink_state *s,
                                const struct mimini_uplink_obs *o, int has_gateway,
                                const char *reason, unsigned long now)
{
    const char *temporary = MIMINI_UPLINK_STATUS ".tmp";
    FILE *out = fopen(temporary, "w");
    int band;

    if (!out)
        return;
    fprintf(out, "preferred_ghz=%s\nactive_ghz=%s\nactive_ifname=%s\nphase=%s\n",
            mimini_band_name[s->preferred], mimini_band_name[s->active],
            mimini_ifname[s->active],
            s->phase == MIMINI_VERIFYING ? "verifying" : "steady");
    for (band = MIMINI_2G; band <= MIMINI_5G; ++band) {
        fprintf(out, "%s_associated=%d\n", mimini_ifname[band], o->associated[band]);
        if (o->rssi[band] == MIMINI_RSSI_UNKNOWN)
            fprintf(out, "%s_rssi_dbm=unknown\n", mimini_ifname[band]);
        else
            fprintf(out, "%s_rssi_dbm=%d\n", mimini_ifname[band], o->rssi[band]);
    }
    fprintf(out, "gateway=%s\nfailed_checks=%u\npreferred_good_checks=%u\n"
            "seconds_since_switch=%lu\nhold_seconds=%lu\nlast_reason=%s\n",
            !has_gateway ? "none" : o->gateway_ok ? "reachable" : "unreachable",
            s->bad, s->preferred_good, now - s->switched_at,
            s->hold_until > now ? s->hold_until - now : 0UL, reason);
    if (fclose(out) == 0)
        rename(temporary, MIMINI_UPLINK_STATUS);
}

static int mimini_lock(void)
{
    char pid[16];
    int fd = open(MIMINI_UPLINK_LOCK, O_RDWR | O_CREAT, 0644);
    int length;

    if (fd < 0 || lockf(fd, F_TLOCK, 0) != 0)
        return -1;
    length = snprintf(pid, sizeof(pid), "%d\n", (int)getpid());
    if (ftruncate(fd, 0) != 0 || write(fd, pid, (size_t)length) != length)
        return -1;
    return fd; /* held until exit */
}

static int mimini_daemon(enum mimini_band preferred, enum mimini_band active)
{
    struct mimini_uplink_params params;
    struct mimini_uplink_state state;
    struct mimini_uplink_obs obs;
    struct sigaction action;
    unsigned short sequence = 0;
    int fd, has_gateway;

    mimini_uplink_defaults(&params);
    if (!mimini_uplink_init(&state, &params, preferred, active, mimini_now()))
        return 2;
    if (mimini_lock() < 0) {
        fprintf(stderr, "mimini-uplink: already running\n");
        return 1;
    }
    memset(&action, 0, sizeof(action));
    action.sa_handler = mimini_on_signal;
    sigaction(SIGTERM, &action, NULL);
    sigaction(SIGINT, &action, NULL);
    signal(SIGPIPE, SIG_IGN);
    openlog("mimini-uplink", LOG_PID, LOG_DAEMON);
    syslog(LOG_NOTICE, "automatic Wi-Fi uplink: %s GHz preferred, %s GHz active",
           mimini_band_name[preferred], mimini_band_name[active]);
    fd = socket(AF_INET, SOCK_DGRAM, 0);
    if (fd < 0) {
        syslog(LOG_ERR, "no wireless ioctl socket: %s", strerror(errno));
        return 1;
    }
    while (!mimini_stop) {
        struct mimini_uplink_decision decision;
        unsigned long now = mimini_now();

        mimini_observe(fd, state.active, &sequence, &obs, &has_gateway);
        decision = mimini_uplink_step(&state, &params, &obs, now);
        if (decision.action == MIMINI_SWITCH) {
            syslog(LOG_NOTICE, "switching WAN to %s GHz (%s): %s",
                   mimini_band_name[decision.band], mimini_ifname[decision.band],
                   decision.reason);
            if (mimini_apply(decision.band) != 0)
                syslog(LOG_ERR, "could not request the WAN restart: %s", strerror(errno));
        }
        mimini_write_status(&state, &obs, has_gateway, decision.reason, now);
        sleep(MIMINI_CHECK_INTERVAL);
    }
    close(fd);
    unlink(MIMINI_UPLINK_STATUS);
    syslog(LOG_NOTICE, "stopped");
    return 0;
}

int main(int argc, char **argv)
{
    if (argc == 2 && !strcmp(argv[1], "status")) {
        FILE *in = fopen(MIMINI_UPLINK_STATUS, "r");
        char line[128];

        if (!in) {
            puts("automatic uplink=not running");
            return 1;
        }
        while (fgets(line, sizeof(line), in))
            fputs(line, stdout);
        fclose(in);
        return 0;
    }
    if (argc == 4 && !strcmp(argv[1], "run") &&
        mimini_parse_band(argv[2]) != MIMINI_NO_BAND &&
        mimini_parse_band(argv[3]) != MIMINI_NO_BAND)
        return mimini_daemon(mimini_parse_band(argv[2]), mimini_parse_band(argv[3]));
    fprintf(stderr, "usage: %s run <preferred 2|5> <active 2|5>\n"
                    "       %s status\n", argv[0], argv[0]);
    return 2;
}
