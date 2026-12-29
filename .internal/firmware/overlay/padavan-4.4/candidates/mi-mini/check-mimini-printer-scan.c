/* Host check for mimini-printer-scan: ARP filtering, parallel probes, cache.
 * Build: gcc -std=gnu99 -Wall -Wextra -Werror check-mimini-printer-scan.c */

#include <assert.h>

#define MIMINI_PROC_ARP "/tmp/mimini-printer-test/arp"
#define MIMINI_LAN_IFNAME "lo"
#define main mimini_printer_main
#include "mimini-printer-scan.c"
#undef main

static int listen_on(unsigned short port)
{
    struct sockaddr_in at;
    int fd = socket(AF_INET, SOCK_STREAM, 0), on = 1;

    assert(fd >= 0);
    setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &on, sizeof(on));
    memset(&at, 0, sizeof(at));
    at.sin_family = AF_INET;
    at.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    at.sin_port = htons(port);
    if (bind(fd, (struct sockaddr *)&at, sizeof(at)) != 0 || listen(fd, 4) != 0) {
        close(fd);
        return -1;
    }
    return fd;
}

int main(void)
{
    char text[512];
    unsigned short base;
    int a = -1, c = -1;
    FILE *f;
    size_t length;

    /* Two free consecutive-ish ports: base and base+2 open, base+1 closed. */
    for (base = 47100; base < 48000; base += 3) {
        a = listen_on(base);
        c = listen_on((unsigned short)(base + 2));
        if (a >= 0 && c >= 0)
            break;
        if (a >= 0) close(a);
        if (c >= 0) close(c);
        a = c = -1;
    }
    assert(a >= 0 && c >= 0);
    assert(system("rm -rf /tmp/mimini-printer-test && mkdir -p /tmp/mimini-printer-test") == 0);
    f = fopen(MIMINI_PROC_ARP, "w");
    assert(f);
    fputs("IP address       HW type     Flags       HW address            Mask     Device\n"
          "127.0.0.1        0x1         0x2         02:00:00:00:00:01     *        lo\n"
          "127.0.0.2        0x1         0x2         02:00:00:00:00:02     *        lo\n"
          "127.0.0.3        0x1         0x0         00:00:00:00:00:00     *        lo\n"
          "127.0.0.4        0x1         0x2         02:00:00:00:00:04     *        eth2.2\n"
          "bogus line\n", f);
    assert(fclose(f) == 0);

    f = fopen("/tmp/mimini-printer-test/out", "w+");
    assert(f);
    /* Only 127.0.0.1 answers, on base and base+2; 127.0.0.2 refuses all ports. */
    assert(mimini_scan(f, MIMINI_PROC_ARP, "lo", base, 500) == 1);
    rewind(f);
    length = fread(text, 1, sizeof(text) - 1, f);
    text[length] = 0;
    fclose(f);
    {
        char expected[96];

        snprintf(expected, sizeof(expected), "127.0.0.1 02:00:00:00:00:01 %u,%u\n",
                 (unsigned)base, (unsigned)base + 2);
        assert(!strcmp(text, expected));
    }

    /* The ARP reader skips incomplete entries and other interfaces. */
    {
        struct mimini_host hosts[8];

        f = fopen(MIMINI_PROC_ARP, "r");
        assert(f && mimini_read_hosts(f, "lo", hosts, 8) == 2);
        fclose(f);
        f = fopen(MIMINI_PROC_ARP, "r");
        assert(f && mimini_read_hosts(f, "lo", hosts, 1) == 1);
        fclose(f);
    }

    /* Cache: written with a timestamp, then left alone while fresh. */
    assert(mimini_refresh_cache("/tmp/mimini-printer-test/cache", time(NULL)) == 0);
    f = fopen("/tmp/mimini-printer-test/cache", "r");
    assert(f && fgets(text, sizeof(text), f) && !strncmp(text, "# scanned ", 10));
    fclose(f);
    assert(system("echo stale > /tmp/mimini-printer-test/cache.marker") == 0);
    assert(mimini_refresh_cache("/tmp/mimini-printer-test/cache", time(NULL)) == 0);
    f = fopen("/tmp/mimini-printer-test/cache", "r");
    assert(f && fgets(text, sizeof(text), f) && !strncmp(text, "# scanned ", 10));
    fclose(f);
    /* A missing ARP table is reported, not fatal, for an old cache. */
    assert(unlink(MIMINI_PROC_ARP) == 0);
    assert(mimini_refresh_cache("/tmp/mimini-printer-test/cache", time(NULL) + 3600) == 0);
    f = fopen("/tmp/mimini-printer-test/cache", "r");
    assert(f && fgets(text, sizeof(text), f) && fgets(text, sizeof(text), f));
    assert(!strcmp(text, "# no ARP table\n"));
    fclose(f);
    close(a);
    close(c);
    puts("PASS Mi Mini printer scan: ARP filter, parallel TCP probes, cache freshness");
    return 0;
}
