/* Host checks for the Mi Mini automatic uplink policy and daemon helpers.
 * Build: gcc -std=gnu99 -Wall -Wextra -Werror check-mimini-uplink.c
 * The ICMP check needs CAP_NET_RAW (root or a default Docker container). */

#include <assert.h>
#include <signal.h>
#include <stdio.h>
#include <sys/types.h>

static pid_t mimini_test_rc_pid;
static volatile sig_atomic_t mimini_test_signals;

#define MIMINI_UPLINK_STATUS "/tmp/mimini-uplink-test/status"
#define MIMINI_UPLINK_LOCK "/tmp/mimini-uplink-test/lock"
#define MIMINI_NVRAM "/tmp/mimini-uplink-test/nvram"
#define MIMINI_RC_NOTIFY "/tmp/mimini-uplink-test/notify"
#define MIMINI_RC_INCOMPLETE "/tmp/mimini-uplink-test/incomplete"
#define MIMINI_PROC_ROUTE "/tmp/mimini-uplink-test/route"
#define MIMINI_RC_PID mimini_test_rc_pid
#define main mimini_uplink_main
#include "mimini-uplink.c"
#undef main

static void on_usr1(int sig)
{
    (void)sig;
    mimini_test_signals++;
}

static struct mimini_uplink_obs obs(int a2, int r2, int a5, int r5, int gateway)
{
    struct mimini_uplink_obs o;

    memset(&o, 0, sizeof(o));
    o.associated[MIMINI_2G] = a2;
    o.rssi[MIMINI_2G] = r2;
    o.associated[MIMINI_5G] = a5;
    o.rssi[MIMINI_5G] = r5;
    o.gateway_ok = gateway;
    return o;
}

#define U MIMINI_RSSI_UNKNOWN

static void check_policy(void)
{
    struct mimini_uplink_params p;
    struct mimini_uplink_state s;
    struct mimini_uplink_decision d;
    struct mimini_uplink_obs o;
    unsigned long t = 1000;
    unsigned i;

    mimini_uplink_defaults(&p);
    assert(!mimini_uplink_init(&s, &p, MIMINI_NO_BAND, MIMINI_5G, t));
    assert(!mimini_uplink_init(&s, &p, MIMINI_5G, MIMINI_NO_BAND, t));
    assert(mimini_uplink_init(&s, &p, MIMINI_5G, MIMINI_5G, t));

    /* A healthy preferred uplink stays. */
    o = obs(1, -60, 1, -60, 1);
    d = mimini_uplink_step(&s, &p, &o, t += 5);
    assert(d.action == MIMINI_STAY && d.band == MIMINI_5G);

    /* Failover only after three failed checks, to a usable standby. */
    o = obs(1, -60, 1, -60, 0);
    assert(mimini_uplink_step(&s, &p, &o, t += 5).action == MIMINI_STAY);
    assert(mimini_uplink_step(&s, &p, &o, t += 5).action == MIMINI_STAY);
    d = mimini_uplink_step(&s, &p, &o, t += 5);
    assert(d.action == MIMINI_SWITCH && d.band == MIMINI_2G);
    assert(s.active == MIMINI_2G && s.previous == MIMINI_5G && s.phase == MIMINI_VERIFYING);

    /* The new uplink reaches its gateway: verified. */
    o = obs(1, -60, 1, -60, 0);
    assert(mimini_uplink_step(&s, &p, &o, t += 5).action == MIMINI_STAY);
    o = obs(1, -60, 1, -60, 1);
    d = mimini_uplink_step(&s, &p, &o, t += 5);
    assert(d.action == MIMINI_STAY && s.phase == MIMINI_STEADY && s.backoff == p.backoff_initial);

    /* A weak preferred band does not count towards the return. */
    for (i = 0; i < 20; ++i) {
        o = obs(1, -60, 1, -80, 1);
        assert(mimini_uplink_step(&s, &p, &o, t += 5).action == MIMINI_STAY);
    }
    assert(s.preferred_good == 0);

    /* A strong preferred band returns only after the dwell time. */
    for (i = 0; i + 1 < p.recover_checks; ++i) {
        o = obs(1, -60, 1, U, 1);
        assert(mimini_uplink_step(&s, &p, &o, t += 5).action == MIMINI_STAY);
    }
    /* Dwell not yet met: switched_at is about 125 s ago. */
    assert(t - s.switched_at < p.min_dwell);
    o = obs(1, -60, 1, -65, 1);
    assert(mimini_uplink_step(&s, &p, &o, t += 5).action == MIMINI_STAY);
    t = s.switched_at + p.min_dwell;
    d = mimini_uplink_step(&s, &p, &o, t);
    assert(d.action == MIMINI_SWITCH && d.band == MIMINI_5G && s.phase == MIMINI_VERIFYING);

    /* Verification fails: revert without verifying, hold and double the backoff. */
    o = obs(1, -60, 1, -60, 0);
    assert(mimini_uplink_step(&s, &p, &o, t + 30).action == MIMINI_STAY);
    d = mimini_uplink_step(&s, &p, &o, t += p.verify_timeout);
    assert(d.action == MIMINI_SWITCH && d.band == MIMINI_2G && s.phase == MIMINI_STEADY);
    assert(s.hold_until == t + p.backoff_initial && s.backoff == 2 * p.backoff_initial);

    /* No switch during the hold, even with the active uplink failing. */
    for (i = 0; i < 6; ++i) {
        d = mimini_uplink_step(&s, &p, &o, t += 5);
        assert(d.action == MIMINI_STAY);
    }
    t = s.hold_until;
    d = mimini_uplink_step(&s, &p, &o, t);
    assert(d.action == MIMINI_SWITCH && d.band == MIMINI_5G);

    /* Repeated failures cap the backoff. */
    for (i = 0; i < 8; ++i) {
        d = mimini_uplink_step(&s, &p, &o, t += p.verify_timeout);
        assert(d.action == MIMINI_SWITCH);
        t = s.hold_until;
        s.bad = p.fail_checks;
        d = mimini_uplink_step(&s, &p, &o, t);
        assert(d.action == MIMINI_SWITCH && s.phase == MIMINI_VERIFYING);
    }
    assert(s.backoff == p.backoff_max);

    /* Verification fails with no usable previous band: stay. */
    o = obs(0, U, 1, -60, 0);
    if (s.active == MIMINI_2G)
        o = obs(1, -60, 0, U, 0);
    d = mimini_uplink_step(&s, &p, &o, t += p.verify_timeout);
    assert(d.action == MIMINI_STAY && s.phase == MIMINI_STEADY);

    /* Both bands down, or a standby below the failover signal: no switch. */
    assert(mimini_uplink_init(&s, &p, MIMINI_2G, MIMINI_2G, t));
    for (i = 0; i < 10; ++i) {
        o = obs(0, U, 0, U, 0);
        assert(mimini_uplink_step(&s, &p, &o, t += 5).action == MIMINI_STAY);
        o = obs(0, U, 1, -90, 0);
        assert(mimini_uplink_step(&s, &p, &o, t += 5).action == MIMINI_STAY);
    }
    /* A standby with an unknown signal is accepted. */
    o = obs(0, U, 1, U, 0);
    d = mimini_uplink_step(&s, &p, &o, t += 5);
    assert(d.action == MIMINI_SWITCH && d.band == MIMINI_5G);
}

static void write_file(const char *path, const char *text, mode_t mode)
{
    FILE *f = fopen(path, "w");

    assert(f && fputs(text, f) >= 0 && fclose(f) == 0);
    assert(chmod(path, mode) == 0);
}

static void check_helpers(void)
{
    struct in_addr gateway;
    char text[256];
    FILE *f;

    assert(system("rm -rf /tmp/mimini-uplink-test && mkdir -p /tmp/mimini-uplink-test/notify "
                  "/tmp/mimini-uplink-test/incomplete") == 0);
    assert(mimini_parse_band("2") == MIMINI_2G && mimini_parse_band("5") == MIMINI_5G);
    assert(mimini_parse_band("2.4") == MIMINI_NO_BAND && mimini_parse_band("") == MIMINI_NO_BAND);

    /* Default route lookup: only a gateway route on the requested interface. */
    write_file(MIMINI_PROC_ROUTE,
               "Iface\tDestination\tGateway \tFlags\tRefCnt\tUse\tMetric\tMask\n"
               "apcli0\t0000A8C0\t00000000\t0001\t0\t0\t0\t00FFFFFF\n"
               "apclii0\t00000000\t0101A8C0\t0003\t0\t0\t0\t00000000\n", 0644);
    assert(!mimini_gateway("apcli0", &gateway));
    assert(mimini_gateway("apclii0", &gateway));
    assert(!strcmp(inet_ntoa(gateway), "192.168.1.1"));

    /* The switch sets the NVRAM key and notifies RC. */
    write_file(MIMINI_NVRAM, "#!/bin/sh\necho \"$@\" > /tmp/mimini-uplink-test/nvram.args\n", 0755);
    mimini_test_rc_pid = getpid();
    signal(SIGUSR1, on_usr1);
    assert(mimini_apply(MIMINI_5G) == 0);
    assert(mimini_test_signals == 1);
    f = fopen("/tmp/mimini-uplink-test/nvram.args", "r");
    assert(f && fgets(text, sizeof(text), f) && fclose(f) == 0);
    assert(!strcmp(text, "set mimini_uplink_active=5\n"));
    assert(access(MIMINI_RC_NOTIFY "/restart_whole_wan", F_OK) == 0);
    assert(access(MIMINI_RC_INCOMPLETE "/restart_whole_wan", F_OK) == 0);
    write_file(MIMINI_NVRAM, "#!/bin/sh\nexit 1\n", 0755);
    assert(mimini_apply(MIMINI_2G) != 0 && mimini_test_signals == 1);

    /* A missing interface yields no association and no signal. */
    {
        int fd = socket(AF_INET, SOCK_DGRAM, 0);

        assert(fd >= 0);
        assert(mimini_query_apcli(fd, "no-mimini-apcli", MIMINI_5G) == MIMINI_NO_BAND);
        assert(mimini_query_rssi(fd, "no-mimini-apcli") == MIMINI_RSSI_UNKNOWN);
        close(fd);
    }

    /* ICMP echo on loopback answers; an unbound interface does not. */
    gateway.s_addr = htonl(INADDR_LOOPBACK);
    assert(mimini_ping("lo", gateway, 7, 1000) == 1);
    assert(mimini_ping("no-mimini-apcli", gateway, 8, 300) == 0);

    /* Status output and the command line. */
    {
        struct mimini_uplink_params p;
        struct mimini_uplink_state s;
        struct mimini_uplink_obs o = obs(1, -61, 0, U, 1);
        char *argv_status[] = { "mimini-uplink", "status", NULL };
        char *argv_bad[] = { "mimini-uplink", "run", "2.4", "5", NULL };

        mimini_uplink_defaults(&p);
        assert(mimini_uplink_init(&s, &p, MIMINI_5G, MIMINI_2G, 100));
        mimini_write_status(&s, &o, 1, "steady", 130);
        f = fopen(MIMINI_UPLINK_STATUS, "r");
        assert(f);
        assert(fread(text, 1, sizeof(text) - 1, f) > 0);
        fclose(f);
        assert(strstr(text, "preferred_ghz=5\nactive_ghz=2.4\nactive_ifname=apcli0\n"));
        assert(strstr(text, "apcli0_rssi_dbm=-61\n") && strstr(text, "apclii0_rssi_dbm=unknown\n"));
        assert(mimini_uplink_main(2, argv_status) == 0);
        assert(mimini_uplink_main(4, argv_bad) == 2);
        unlink(MIMINI_UPLINK_STATUS);
        assert(mimini_uplink_main(2, argv_status) == 1);
    }
}

int main(void)
{
    check_policy();
    check_helpers();
    puts("PASS Mi Mini uplink policy, route lookup, switch request, ICMP and status");
    return 0;
}
