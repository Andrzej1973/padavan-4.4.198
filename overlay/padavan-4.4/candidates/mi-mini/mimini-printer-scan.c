/* Mi Mini: read-only inventory of network printers on the LAN.
 *
 *   mimini-printer-scan                 print the printers found now
 *   mimini-printer-scan --cache FILE    refresh FILE unless it is fresh
 *
 * Hosts come from the kernel ARP table on the LAN bridge; nothing is sent
 * to other networks. A host is listed when it accepts TCP on a printing
 * port: 9100 (RAW/JetDirect), 515 (LPR) or 631 (IPP). Each line reads
 * "<ipv4> <mac> <port>[,<port>...]". The cache starts with
 * "# scanned <unix time>". */

#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#ifndef MIMINI_PROC_ARP
#define MIMINI_PROC_ARP "/proc/net/arp"
#endif
#ifndef MIMINI_LAN_IFNAME
#define MIMINI_LAN_IFNAME "br0"
#endif
#define MIMINI_MAX_HOSTS 64
#define MIMINI_PORTS 3
#define MIMINI_CACHE_FRESH 30 /* seconds */

static const unsigned short mimini_printer_ports[MIMINI_PORTS] = { 9100, 515, 631 };

struct mimini_host {
    struct in_addr ip;
    char mac[18];
    int open[MIMINI_PORTS];
};

/* Complete ARP entries on ifname; returns the number stored. */
static int mimini_read_hosts(FILE *arp, const char *ifname,
                             struct mimini_host *hosts, int max)
{
    char line[256], ip[64], hw[32], flags[16], mac[32], mask[32], dev[32];
    int count = 0;

    if (!fgets(line, sizeof(line), arp))
        return 0;
    while (count < max && fgets(line, sizeof(line), arp)) {
        unsigned long flag;
        struct in_addr address;

        if (sscanf(line, "%63s %31s %15s %31s %31s %31s", ip, hw, flags, mac, mask, dev) != 6)
            continue;
        flag = strtoul(flags, NULL, 16);
        if (strcmp(dev, ifname) || !(flag & 0x2) || strlen(mac) != 17 ||
            !strcmp(mac, "00:00:00:00:00:00") || inet_pton(AF_INET, ip, &address) != 1)
            continue;
        memset(&hosts[count], 0, sizeof(hosts[count]));
        hosts[count].ip = address;
        memcpy(hosts[count].mac, mac, 18);
        count++;
    }
    return count;
}

/* Non-blocking connects to every host and port at once, bounded by timeout_ms. */
static void mimini_probe(struct mimini_host *hosts, int count, unsigned short port_base_override,
                         int timeout_ms)
{
    struct pollfd fds[MIMINI_MAX_HOSTS * MIMINI_PORTS];
    int owner[MIMINI_MAX_HOSTS * MIMINI_PORTS], slot[MIMINI_MAX_HOSTS * MIMINI_PORTS];
    int n = 0, i, p, pending;
    struct timespec start, now;

    for (i = 0; i < count; ++i)
        for (p = 0; p < MIMINI_PORTS; ++p) {
            struct sockaddr_in to;
            int fd = socket(AF_INET, SOCK_STREAM, 0);

            if (fd < 0)
                continue;
            fcntl(fd, F_SETFL, fcntl(fd, F_GETFL) | O_NONBLOCK);
            memset(&to, 0, sizeof(to));
            to.sin_family = AF_INET;
            to.sin_addr = hosts[i].ip;
            to.sin_port = htons(port_base_override ? (unsigned short)(port_base_override + p)
                                                   : mimini_printer_ports[p]);
            if (connect(fd, (struct sockaddr *)&to, sizeof(to)) == 0) {
                hosts[i].open[p] = 1;
                close(fd);
                continue;
            }
            if (errno != EINPROGRESS) {
                close(fd);
                continue;
            }
            fds[n].fd = fd;
            fds[n].events = POLLOUT;
            owner[n] = i;
            slot[n] = p;
            n++;
        }
    clock_gettime(CLOCK_MONOTONIC, &start);
    pending = n;
    while (pending > 0) {
        long elapsed;
        int ready;

        clock_gettime(CLOCK_MONOTONIC, &now);
        elapsed = (now.tv_sec - start.tv_sec) * 1000 + (now.tv_nsec - start.tv_nsec) / 1000000;
        if (elapsed >= timeout_ms)
            break;
        ready = poll(fds, (nfds_t)n, (int)(timeout_ms - elapsed));
        if (ready <= 0)
            break;
        for (i = 0; i < n; ++i) {
            int error = 0;
            socklen_t length = sizeof(error);

            if (fds[i].fd < 0 || !fds[i].revents)
                continue;
            if (getsockopt(fds[i].fd, SOL_SOCKET, SO_ERROR, &error, &length) == 0 && !error)
                hosts[owner[i]].open[slot[i]] = 1;
            close(fds[i].fd);
            fds[i].fd = -1;
            pending--;
        }
    }
    for (i = 0; i < n; ++i)
        if (fds[i].fd >= 0)
            close(fds[i].fd);
}

static int mimini_write(FILE *out, const struct mimini_host *hosts, int count,
                        unsigned short port_base_override)
{
    int i, p, found = 0;

    for (i = 0; i < count; ++i) {
        const char *separator = " ";
        char ip[INET_ADDRSTRLEN];

        for (p = 0; p < MIMINI_PORTS && !hosts[i].open[p]; ++p)
            ;
        if (p == MIMINI_PORTS)
            continue;
        inet_ntop(AF_INET, &hosts[i].ip, ip, sizeof(ip));
        fprintf(out, "%s %s", ip, hosts[i].mac);
        for (p = 0; p < MIMINI_PORTS; ++p)
            if (hosts[i].open[p]) {
                fprintf(out, "%s%u", separator, port_base_override ?
                        (unsigned)(port_base_override + p) : (unsigned)mimini_printer_ports[p]);
                separator = ",";
            }
        fputc('\n', out);
        found++;
    }
    return found;
}

static int mimini_scan(FILE *out, const char *arp_path, const char *ifname,
                       unsigned short port_base_override, int timeout_ms)
{
    struct mimini_host hosts[MIMINI_MAX_HOSTS];
    FILE *arp = fopen(arp_path, "r");
    int count;

    if (!arp)
        return -1;
    count = mimini_read_hosts(arp, ifname, hosts, MIMINI_MAX_HOSTS);
    fclose(arp);
    mimini_probe(hosts, count, port_base_override, timeout_ms);
    return mimini_write(out, hosts, count, port_base_override);
}

/* Refresh the cache under a lock unless another scan ran recently. */
static int mimini_refresh_cache(const char *path, time_t now)
{
    char lock_path[256], temporary[256];
    struct stat st;
    FILE *out;
    int lock;

    if (snprintf(lock_path, sizeof(lock_path), "%s.lock", path) >= (int)sizeof(lock_path) ||
        snprintf(temporary, sizeof(temporary), "%s.tmp", path) >= (int)sizeof(temporary))
        return 2;
    lock = open(lock_path, O_RDWR | O_CREAT, 0644);
    if (lock < 0)
        return 1;
    if (flock(lock, LOCK_EX | LOCK_NB) != 0) {
        close(lock);
        return 0; /* a scan is already running */
    }
    if (stat(path, &st) == 0 && now - st.st_mtime >= 0 && now - st.st_mtime < MIMINI_CACHE_FRESH) {
        close(lock);
        return 0;
    }
    out = fopen(temporary, "w");
    if (!out) {
        close(lock);
        return 1;
    }
    fprintf(out, "# scanned %ld\n", (long)now);
    if (mimini_scan(out, MIMINI_PROC_ARP, MIMINI_LAN_IFNAME, 0, 800) < 0)
        fputs("# no ARP table\n", out);
    if (fclose(out) != 0 || rename(temporary, path) != 0) {
        close(lock);
        return 1;
    }
    close(lock);
    return 0;
}

int main(int argc, char **argv)
{
    if (argc == 1)
        return mimini_scan(stdout, MIMINI_PROC_ARP, MIMINI_LAN_IFNAME, 0, 800) < 0;
    if (argc == 3 && !strcmp(argv[1], "--cache"))
        return mimini_refresh_cache(argv[2], time(NULL));
    fprintf(stderr, "usage: %s [--cache FILE]\n", argv[0]);
    return 2;
}
