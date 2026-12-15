"""Bind candidate lifecycle callbacks to actual rc Wi-Fi routines, isolated only."""
import argparse
from pathlib import Path
p = argparse.ArgumentParser(); p.add_argument('source', type=Path)
rc = p.parse_args().source / 'trunk/user/rc'
path = rc / 'net_wifi.c'; text = path.read_text()
init_path = rc / 'init.c'; init = init_path.read_text()
reaped = '\t\twr_band_child_reaped(pid, status);\n'
if init.count(reaped) != 1 or init.count('#include "wr-band-child-owner.h"\n') != 1:
    raise ValueError('Owned child reaper anchor changed; no files written')
init = init.replace('#include "wr-band-child-owner.h"\n',
    '#include "wr-band-child-owner.h"\n#include "wr-band-wifi-lifecycle.h"\n').replace(reaped,
    reaped + '\t\tif (wr_band_wifi_child_exit(pid, status)) sig_usr1_received = 1;\n')
wait = '\t\tsigemptyset(&ss);'
after_wait = '\t\t/* Handle SIGUSR1 signal */'
if init.count(wait) != 1 or init.count(after_wait) != 1:
    raise ValueError('Init signal wait anchors changed')
init = init.replace(wait, wait + """
#ifdef USE_WR_BAND_STEERING_PROFILE
        sigset_t blocked;
        sigemptyset(&blocked);
        sigaddset(&blocked, SIGUSR1);
        sigaddset(&blocked, SIGALRM);
        sigaddset(&blocked, SIGCHLD);
        sigprocmask(SIG_BLOCK, &blocked, &ss);
#endif
""").replace(after_wait, """#ifdef USE_WR_BAND_STEERING_PROFILE
        /* Restore the mask even when a notification was already pending. */
        sigprocmask(SIG_SETMASK, &ss, NULL);
#endif
""" + after_wait, 1)
dispatch_path = rc / 'rc.c'; dispatch = dispatch_path.read_text()
anchor = '\t\telse if (!strcmp(entry->d_name, RCN_RESTART_WIFI5))\n'
if dispatch.count(anchor) != 1 or dispatch.count('#include "rc.h"\n') != 1:
    raise ValueError('rc event anchors changed; no files written')
event = r'''#ifdef USE_WR_BAND_STEERING_PROFILE
        else if (!strcmp(entry->d_name, "restart_wr_band_steering"))
        {
            struct wr_band_apply_result result;
            int radio2g = get_enabled_radio_rt();
            int radio5g = get_enabled_radio_wl();
            int status;
            if (radio2g) radio2g = is_radio_allowed_rt();
            if (radio5g) radio5g = is_radio_allowed_wl();
            status = wr_band_apply_wifi_settings(nvram_match("wr_bs_enable", "1"),
                                                 !!radio2g, !!radio5g, &result);
            nvram_set_int_temp("wr_bs_apply_state", result.state);
            nvram_set_int_temp("wr_bs_off_confirmed", result.off_confirmed);
            if (status < 0)
                logmessage("Band Steering", "Apply failed: state=%d off_confirmed=%d",
                           result.state, result.off_confirmed);
        }
#endif
'''
dispatch = dispatch.replace('#include "rc.h"\n', '#include "rc.h"\n#ifdef USE_WR_BAND_STEERING_PROFILE\n#include "wr-band-wifi-lifecycle.h"\n#endif\n').replace(anchor, event + anchor)
shutdown_anchor = '\tstop_8021x_all();\n\tstop_wifi_all_wl();\n\tstop_wifi_all_rt();\n'
if dispatch.count(shutdown_anchor) != 1:
    raise ValueError('Shutdown ordering anchor changed; no files written')
dispatch = dispatch.replace(shutdown_anchor,
    '#ifdef USE_WR_BAND_STEERING_PROFILE\n\twr_band_wifi_shutdown();\n#endif\n' + shutdown_anchor)
boot_anchor = '\tgen_ralink_config_2g(0);\n\tgen_ralink_config_5g(0);\n\tload_wireless_modules();\n'
ready_anchor = '\tstart_services_once(is_ap_mode);\n'
if dispatch.count(boot_anchor) != 1 or dispatch.count(ready_anchor) != 1:
    raise ValueError('Boot Wi-Fi ordering anchors changed; no files written')
boot = '''#ifdef USE_WR_BAND_STEERING_PROFILE
\tnvram_set_int_temp("wr_bs_boot_profiles_ready", 0);
\tif (!wr_band_wifi_prepare_boot()) {
\t\tload_wireless_modules();
\t\tnvram_set_int_temp("wr_bs_boot_profiles_ready", 1);
\t} else {
\t\tlogmessage("Band Steering", "Boot profile write failed; wireless modules not loaded");
\t}
#else
''' + boot_anchor + '#endif\n'
dispatch = dispatch.replace(boot_anchor, boot).replace(ready_anchor,
    ready_anchor + '#ifdef USE_WR_BAND_STEERING_PROFILE\n\twr_band_wifi_startup();\n#endif\n')
dispatch = dispatch.replace('#include "wr-band-wifi-lifecycle.h"\n',
    '#include "wr-band-wifi-lifecycle.h"\n#include "wr-band-profile-io.h"\n')
notify_anchor = '\tDIR *directory = opendir(DIR_RC_NOTIFY);\n'
if dispatch.count(notify_anchor) != 1:
    raise ValueError('Notification context anchor changed; no files written')
dispatch = dispatch.replace(notify_anchor, notify_anchor +
    '#ifdef USE_WR_BAND_STEERING_PROFILE\n\twr_band_wifi_refresh_exit_status();\n#endif\n')
if text.count('#include "rc.h"\n') != 1 or 'wr_band_apply_wifi_settings' in text:
    raise ValueError('Wi-Fi integration anchor changed; no files written')
for name in ['wr-band-profile-io.h', 'wr-band-service-owner.h']:
    if not (rc / name).is_file():
        raise ValueError('Prepare profile and child integration first')
helper = r'''
#ifdef USE_WR_BAND_STEERING_PROFILE
#include "wr-band-profile-io.h"
#include "wr-band-service-owner.h"
#include "wr-band-profile-policy.h"
#include <sys/wait.h>
#include <signal.h>
#include <time.h>
static struct wr_band_service_owner wr_wifi_owner;
static struct wr_band_apply_result wr_wifi_apply_result;
#ifdef WR_IOT_STEERING_RESTART
static uint64_t wr_wifi_pending_ticket;
#endif
static int wr_wifi_boot_pending;
/* Last daemon pid we spawned, kept after ownership is cleared so a lost
 * owner no longer hides the child's exit. */
static pid_t wr_wifi_last_owner_pid;
static int wr_wifi_applying;
static int wr_wifi_shutting_down;
static time_t wr_wifi_retry_after;
enum wr_wifi_recovery_state {
    WR_RECOVERY_NONE, WR_RECOVERY_COOLDOWN, WR_RECOVERY_RECHECK_OFF,
    WR_RECOVERY_FINAL_RECHECK_OFF
};
static enum wr_wifi_recovery_state wr_wifi_recovery_pending;
static int wr_wifi_last_status;
static int wr_wifi_boot_steering;
static volatile sig_atomic_t wr_wifi_exit_pending;
static volatile sig_atomic_t wr_wifi_exit_code, wr_wifi_exit_signal;
struct wr_wifi_apply_context { int radio2g, radio5g; };
static const char *wr_wifi_setting(int band, const char *name, void *context)
{
    (void)context;
    return nvram_wlan_get(band, name);
}
static int wr_wifi_validate(void *p)
{
    struct wr_wifi_apply_context *c = p;
    if (!c->radio2g || !c->radio5g) return -1;
    /* Reject incompatible credentials before stopping a running service. */
    return wr_band_profile_from_settings(1, wr_wifi_setting, NULL) == WR_PROFILE_COMPATIBLE ? 0 : -1;
}
static int wr_wifi_profiles(void *p, int enabled)
{
    (void)p;
    if (wr_band_generate_profiles(enabled)) return -1;
    nvram_set_int_temp("reload_svc_rt", 1);
    nvram_set_int_temp("reload_svc_wl", 1);
    return 0;
}
static int wr_wifi_initialize(void *p)
{
    struct wr_wifi_apply_context *c = p;
    /* Profiles already written. Keep the existing AP/WDS/APCLI/802.1x,
     * guest isolation, WAN, LED and iappd actions of both restart routines. */
#ifdef WR_IOT_STEERING_RESTART
    wr_steering_restart_result = WR_RADIO_ENTRY_NATIVE;
    wr_steering_restart_ticket = 0;
#endif
    restart_wifi_rt(c->radio2g, 0);
#ifdef WR_IOT_STEERING_RESTART
    if (wr_steering_restart_result != WR_RADIO_ENTRY_NATIVE &&
        !wr_steering_restart_ticket)
        return -1;
#endif
    restart_wifi_wl(c->radio5g, 0);
#ifdef WR_IOT_STEERING_RESTART
    if (wr_steering_restart_ticket) {
        wr_wifi_pending_ticket = wr_steering_restart_ticket;
        return WR_RADIOS_PENDING;
    }
#endif
    if (c->radio2g && !is_interface_up(IFNAME_2G_MAIN)) {
        logmessage("Band Steering", "2.4 GHz Main is down at restart verification (%s)", IFNAME_2G_MAIN);
        return -1;
    }
    if (c->radio5g && !is_interface_up(IFNAME_5G_MAIN)) {
        logmessage("Band Steering", "5 GHz Main is down at restart verification (%s)", IFNAME_5G_MAIN);
        return -1;
    }
    return 0;
}
void wr_band_wifi_restart_finished(uint64_t ticket, int completed)
{
#ifdef WR_IOT_STEERING_RESTART
    int ready;
    if (!ticket || ticket != wr_wifi_pending_ticket ||
        wr_wifi_owner.pending_result != &wr_wifi_apply_result)
        return;
    wr_wifi_pending_ticket = 0;
    ready = completed && !wr_wifi_shutting_down &&
        (!wr_wifi_owner.pending_enabled ||
         (is_interface_up(IFNAME_2G_MAIN) && is_interface_up(IFNAME_5G_MAIN)));
    wr_wifi_last_status = wr_band_service_complete(&wr_wifi_owner,
        IFNAME_2G_MAIN, IFNAME_5G_MAIN, ready, &wr_wifi_apply_result);
    if (wr_wifi_owner.pid > 1) wr_wifi_last_owner_pid = wr_wifi_owner.pid;
    nvram_set_int_temp("wr_bs_apply_state", wr_wifi_apply_result.state);
    nvram_set_int_temp("wr_bs_off_confirmed", wr_wifi_apply_result.off_confirmed);
#else
    (void)ticket;
    (void)completed;
#endif
}
/* rc caller must serialize settings across the whole call and provide actual
 * scheduled radio states. This endpoint is not yet dispatched by rc events. */
int wr_band_apply_wifi_settings(int enabled, int radio2g, int radio5g,
                               struct wr_band_apply_result *result)
{
    struct wr_wifi_apply_context context = {radio2g, radio5g};
    struct wr_band_lifecycle_ops ops = {wr_wifi_validate, NULL,
        wr_wifi_profiles, wr_wifi_initialize, NULL};
    int status;
    if (!result || wr_wifi_applying || wr_wifi_owner.pending_result ||
        (radio2g != 0 && radio2g != 1) ||
        (radio5g != 0 && radio5g != 1)) {
        if (result) { result->state = WR_APPLY_REJECTED; result->off_confirmed = 0; }
        return -1;
    }
    wr_wifi_recovery_pending = WR_RECOVERY_NONE;
    wr_wifi_boot_pending = 0;
    wr_wifi_applying = 1;
    status = wr_band_service_apply(&wr_wifi_owner, IFNAME_2G_MAIN, IFNAME_5G_MAIN,
                                  &ops, &context, enabled, &wr_wifi_apply_result);
    *result = wr_wifi_apply_result;
    if (wr_wifi_owner.pid > 1) wr_wifi_last_owner_pid = wr_wifi_owner.pid;
    wr_wifi_applying = 0;
    return status;
}
int wr_band_handle_wifi_restart(int band, int radio_on)
{
    struct wr_band_apply_result result;
    int radio2g, radio5g, enabled, status, requested, profile = WR_PROFILE_DISABLED;
    /* A previous failed apply still needs verified OFF, even after the user
     * disables the request and no child PID remains. */
    if (wr_wifi_applying || (!wr_wifi_owner.pid && !wr_wifi_last_status &&
                            !nvram_match("wr_bs_enable", "1")))
        return 0;
    radio2g = get_enabled_radio_rt();
    radio5g = get_enabled_radio_wl();
    if (radio2g) radio2g = is_radio_allowed_rt();
    if (radio5g) radio5g = is_radio_allowed_wl();
    if (band) radio5g = radio_on; else radio2g = radio_on;
    requested = nvram_match("wr_bs_enable", "1");
    if (requested && radio2g && radio5g)
        profile = wr_band_profile_from_settings(1, wr_wifi_setting, NULL);
    enabled = requested && radio2g && radio5g && profile == WR_PROFILE_COMPATIBLE;
    /* Incompatible settings/radio schedules disable steering, preserving the
     * user's new Wi-Fi settings and persistent requested enable flag. */
    status = wr_band_apply_wifi_settings(enabled, !!radio2g, !!radio5g, &result);
    wr_wifi_last_status = status;
    nvram_set_int_temp("wr_bs_apply_state", result.state);
    nvram_set_int_temp("wr_bs_off_confirmed", result.off_confirmed);
    if (status < 0)
        logmessage("Band Steering", "Wi-Fi restart failed: state=%d off_confirmed=%d",
                   result.state, result.off_confirmed);
    else if (!status && !enabled)
        logmessage("Band Steering", "Wi-Fi apply left steering disabled: requested=%d radio2g=%d radio5g=%d profile=%d off_confirmed=%d",
                   requested, !!radio2g, !!radio5g, profile, result.off_confirmed);
    /* Never bypass failed OFF proof with an ordinary uncoordinated restart. */
    return 1;
}
int wr_band_wifi_shutdown(void)
{
    int status;
    wr_wifi_recovery_pending = WR_RECOVERY_NONE;
    wr_wifi_shutting_down = 1;
    /* No work when steering has never been requested or owned. This is not
     * a driver OFF observation and does not publish OFF confirmation. */
    if (!wr_wifi_owner.pid && !nvram_match("wr_bs_enable", "1")) return 0;
    status = wr_band_service_quiesce(&wr_wifi_owner, IFNAME_2G_MAIN, IFNAME_5G_MAIN);
    nvram_set_int_temp("wr_bs_apply_state", status ? WR_APPLY_OFF_UNVERIFIED : WR_APPLY_OFF_CONFIRMED);
    nvram_set_int_temp("wr_bs_off_confirmed", !status);
    if (status)
        logmessage("Band Steering", "Shutdown OFF acknowledgement unverified");
    return status;
}
int wr_band_wifi_child_exit(pid_t pid, int status)
{
    if (pid <= 1 || (pid != wr_wifi_owner.pid && pid != wr_wifi_last_owner_pid)) return 0;
    /* SIGCHLD path: no NVRAM, allocation or logging from the handler. */
    wr_wifi_exit_code = WIFEXITED(status) ? WEXITSTATUS(status) : -1;
    wr_wifi_exit_signal = WIFSIGNALED(status) ? WTERMSIG(status) : 0;
    wr_wifi_exit_pending = WIFEXITED(status) && WEXITSTATUS(status) == 0 ? 1 : 2;
    return 1;
}
static void wr_wifi_recover_after_exit(void)
{
    int confirmed;
    enum wr_wifi_recovery_state previous_recovery = wr_wifi_recovery_pending;
    if (!wr_wifi_shutting_down && !wr_wifi_applying && !wr_wifi_owner.pending_result &&
        nvram_match("wr_bs_enable", "1") &&
        nvram_match("wr_bs_boot_profiles_ready", "1") &&
        get_enabled_radio_rt() && get_enabled_radio_wl() &&
        is_radio_allowed_rt() && is_radio_allowed_wl() &&
        is_interface_up(IFNAME_2G_MAIN) && is_interface_up(IFNAME_5G_MAIN)) {
        struct timespec now;
        if (clock_gettime(CLOCK_MONOTONIC, &now)) {
            logmessage("Band Steering", "Crash recovery skipped: monotonic clock unavailable");
            return;
        }
        if (now.tv_sec < wr_wifi_retry_after) {
            if (!wr_wifi_recovery_pending)
                logmessage("Band Steering", "Crash recovery deferred: retry cooldown (%ld seconds remaining)",
                       (long)(wr_wifi_retry_after - now.tv_sec));
            if (!wr_wifi_recovery_pending)
                wr_wifi_recovery_pending = WR_RECOVERY_COOLDOWN;
            return;
        }
        wr_wifi_recovery_pending = WR_RECOVERY_NONE;
        if (wr_band_profile_from_settings(1, wr_wifi_setting, NULL) != WR_PROFILE_COMPATIBLE)
            return;
        /* Throttle repeated crashes. Recovery leaves both Wi-Fi radios up. */
        wr_wifi_retry_after = now.tv_sec + 60;
        if (wr_band_service_quiesce(&wr_wifi_owner, IFNAME_2G_MAIN, IFNAME_5G_MAIN)) {
            if (previous_recovery == WR_RECOVERY_RECHECK_OFF)
                wr_wifi_recovery_pending = WR_RECOVERY_FINAL_RECHECK_OFF;
            else if (previous_recovery != WR_RECOVERY_FINAL_RECHECK_OFF)
                wr_wifi_recovery_pending = WR_RECOVERY_RECHECK_OFF;
            logmessage("Band Steering", previous_recovery == WR_RECOVERY_FINAL_RECHECK_OFF ?
                       "Recovery skipped: driver OFF still unverified" :
                       "Recovery deferred: driver OFF unverified");
            return;
        }
        confirmed = !wr_band_service_start(&wr_wifi_owner, IFNAME_2G_MAIN, IFNAME_5G_MAIN);
        if (wr_wifi_owner.pid > 1) wr_wifi_last_owner_pid = wr_wifi_owner.pid;
        nvram_set_int_temp("wr_bs_apply_state", confirmed ? WR_APPLY_RUNNING : WR_APPLY_START_ERROR);
        nvram_set_int_temp("wr_bs_off_confirmed", 0);
        logmessage("Band Steering", "Crash recovery: %s", confirmed ? "running" : "start failed");
    } else {
        wr_wifi_recovery_pending = WR_RECOVERY_NONE;
    }
}
void wr_band_wifi_refresh_exit_status(void)
{
    sigset_t mask, previous;
    int pending, confirmed, exit_code, exit_signal;
    sigemptyset(&mask); sigaddset(&mask, SIGCHLD);
    if (sigprocmask(SIG_BLOCK, &mask, &previous)) return;
    pending = wr_wifi_exit_pending; wr_wifi_exit_pending = 0;
    exit_code = wr_wifi_exit_code; exit_signal = wr_wifi_exit_signal;
    if (sigprocmask(SIG_SETMASK, &previous, NULL)) return;
    if (!pending) return;
    confirmed = pending == 1;
    if (!wr_wifi_owner.pending_result) {
        nvram_set_int_temp("wr_bs_apply_state", confirmed ? WR_APPLY_OFF_CONFIRMED : WR_APPLY_OFF_UNVERIFIED);
        nvram_set_int_temp("wr_bs_off_confirmed", confirmed);
    }
    logmessage("Band Steering", "Owned daemon exited: clean=%d off_confirmed=%d exit=%d signal=%d; requested setting retained",
               confirmed, confirmed, exit_code, exit_signal);
    wr_wifi_last_owner_pid = 0;
    /* Keep ownership until child-owner consumes the cached wait status. */
    if (!confirmed) wr_wifi_recover_after_exit();
}
int wr_band_wifi_prepare_boot(void)
{
    int requested = nvram_match("wr_bs_enable", "1");
    int radio2g = !!get_enabled_radio_rt();
    int radio5g = !!get_enabled_radio_wl();
    int profile = WR_PROFILE_DISABLED;
    wr_wifi_recovery_pending = WR_RECOVERY_NONE;
    if (requested && radio2g && radio5g)
        profile = wr_band_profile_from_settings(1, wr_wifi_setting, NULL);
    wr_wifi_boot_steering = requested && radio2g && radio5g &&
        profile == WR_PROFILE_COMPATIBLE;
    logmessage("Band Steering", "Boot profile decision: requested=%d radio2g=%d radio5g=%d profile=%d steering=%d",
               requested, radio2g, radio5g, profile, wr_wifi_boot_steering);
    if (!wr_band_generate_profiles(wr_wifi_boot_steering))
        return 0;
    if (!wr_wifi_boot_steering)
        return -1;

    /* Rewrite both profiles before loading either module. A partial write
     * is unsafe even when steering is disabled. */
    wr_wifi_boot_steering = 0;
    logmessage("Band Steering", "Boot steering profiles failed; regenerating both with steering disabled");
    return wr_band_generate_profiles(0);
}

int wr_band_wifi_startup(void)
{
    int status;
    if (wr_wifi_recovery_pending) {
        wr_wifi_recover_after_exit();
        return 0;
    }
    wr_wifi_boot_pending = 0;
    if (!nvram_match("wr_bs_enable", "1")) return 0;
    nvram_set_int_temp("wr_bs_off_confirmed", 0);
    if (!nvram_match("wr_bs_boot_profiles_ready", "1") || !wr_wifi_boot_steering) {
        nvram_set_int_temp("wr_bs_apply_state", WR_APPLY_PROFILE_ERROR);
        return -1;
    }
    if (!get_enabled_radio_rt() || !get_enabled_radio_wl() ||
        !is_radio_allowed_rt() || !is_radio_allowed_wl() ||
        !is_interface_up(IFNAME_2G_MAIN) || !is_interface_up(IFNAME_5G_MAIN)) {
        wr_wifi_boot_pending = 1;
        nvram_set_int_temp("wr_bs_apply_state", WR_APPLY_WAITING_RADIOS);
        return 0;
    }
    /* The driver consumed the paired profiles on its first open. */
    status = wr_band_service_start(&wr_wifi_owner, IFNAME_2G_MAIN, IFNAME_5G_MAIN);
    if (wr_wifi_owner.pid > 1) wr_wifi_last_owner_pid = wr_wifi_owner.pid;
    wr_wifi_last_status = status;
    nvram_set_int_temp("wr_bs_apply_state", status ? WR_APPLY_START_ERROR : WR_APPLY_RUNNING);
    return status;
}
int wr_band_wifi_boot_pending(void)
{
    return ((wr_wifi_boot_pending && !wr_wifi_owner.pid) ||
            (wr_wifi_recovery_pending && !wr_wifi_last_owner_pid)) &&
           !wr_wifi_shutting_down && !wr_wifi_owner.pending_result &&
           !wr_wifi_applying && nvram_match("wr_bs_enable", "1") &&
           nvram_match("wr_bs_boot_profiles_ready", "1");
}
/* End of Band Steering Wi-Fi lifecycle. */
#endif
'''
for name, band in [('restart_wifi_rt', 0), ('restart_wifi_wl', 1)]:
    anchor = 'void\n%s(int radio_on, int need_reload_conf)\n{\n' % name
    if text.count(anchor) != 1:
        raise ValueError('Radio restart entry changed; no files written')
    text = text.replace(anchor, anchor + '#ifdef USE_WR_BAND_STEERING_PROFILE\n'
        '\tif (wr_band_handle_wifi_restart(%d, radio_on)) return;\n' % band + '#endif\n')
text = text.replace('#include "rc.h"\n', '#include "rc.h"\n#ifdef USE_WR_BAND_STEERING_PROFILE\n#include "wr-band-wifi-lifecycle.h"\n#endif\n')
path.write_text(text + helper)
dispatch_path.write_text(dispatch)
init_path.write_text(init)
(rc / 'wr-band-wifi-lifecycle.h').write_text('''#ifndef WR_BAND_WIFI_LIFECYCLE_H
#define WR_BAND_WIFI_LIFECYCLE_H
#include "wr-band-lifecycle.h"
#include <sys/types.h>
#include <stdint.h>
void wr_band_wifi_restart_finished(uint64_t ticket, int completed);
/* rc caller serializes NVRAM updates and supplies actual scheduled states.
 * No event dispatcher or WebUI integration is installed by this header. */
int wr_band_apply_wifi_settings(int enabled, int radio2g, int radio5g,
                               struct wr_band_apply_result *result);
int wr_band_handle_wifi_restart(int band, int radio_on);
int wr_band_wifi_shutdown(void);
int wr_band_wifi_prepare_boot(void);
int wr_band_wifi_startup(void);
int wr_band_wifi_boot_pending(void);
int wr_band_wifi_child_exit(pid_t pid, int status);
/* Call from normal rc/WebUI status handling, never from a signal handler. */
void wr_band_wifi_refresh_exit_status(void);
#endif
''')
print('Paired rc callbacks and dedicated steering apply event installed; global settings serialization pending')
