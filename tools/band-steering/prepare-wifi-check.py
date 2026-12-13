"""Extract actual prepared rc callbacks; host mocks never operate a router."""
import argparse
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path)
a=p.parse_args();rc=a.source/'trunk/user/rc';s=(rc/'net_wifi.c').read_text()
start=s.index('static struct wr_band_service_owner wr_wifi_owner;')
helper=s[start:s.index('/* End of Band Steering Wi-Fi lifecycle. */',start)]
test=r'''
#define _POSIX_C_SOURCE 200809L
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <signal.h>
#include <stdarg.h>
#include <time.h>
#include <stdint.h>
#include "wr-band-service-owner.h"
#include "wr-band-profile-policy.h"
#define IFNAME_2G_MAIN "ra0"
#define IFNAME_5G_MAIN "rai0"
static int calls[32], count, incompatible, write_failed, interface_failed;
static int requested, steering_write_failed;
static int boot_ready;
static int stop_failed;
static int off_failed, active_failed, last_state, last_off;
static int diagnostic_count;
static char diagnostic[256];
static void mark(int v);
int wr_band_service_quiesce(struct wr_band_service_owner *owner,const char *a,const char *b)
{ assert(owner && !strcmp(a,IFNAME_2G_MAIN) && !strcmp(b,IFNAME_5G_MAIN)); mark(9); if(!stop_failed)owner->pid=0;return stop_failed; }
static int recovery_starts;
static time_t recovery_now = 100;
static int recovery_clock_gettime(clockid_t clock, struct timespec *now)
{
 assert(clock == CLOCK_MONOTONIC);
 *now = (struct timespec){.tv_sec = recovery_now};
 return 0;
}

int wr_band_service_start(struct wr_band_service_owner *owner,const char *a,const char *b)
{ assert(!owner->pid && a && b); ++recovery_starts; if(active_failed)return active_failed; owner->pid=43; return 0; }
static int nvram_match(const char *key,const char *value)
{ assert(!strcmp(value,"1")); if(!strcmp(key,"wr_bs_boot_profiles_ready"))return boot_ready;assert(!strcmp(key,"wr_bs_enable"));return requested; }
static int get_enabled_radio_rt(void) { return 1; }
static int get_enabled_radio_wl(void) { return 1; }
static int is_radio_allowed_rt(void) { return 1; }
static int is_radio_allowed_wl(void) { return 1; }
static void logmessage(const char *name,const char *format,...)
{ va_list args; assert(name && format); va_start(args,format);
  vsnprintf(diagnostic,sizeof(diagnostic),format,args);va_end(args);++diagnostic_count; }
static void mark(int v) { assert(count<32); calls[count++]=v; }
static char *nvram_wlan_get(int band, const char *key)
{ assert((band==0||band==1) && key); return "fixture"; }
int wr_band_profile_from_settings(int enabled, wr_band_setting_getter get, void *p)
{ assert(enabled==1 && !strcmp(get(0,"ssid",p),"fixture")); mark(1); return incompatible ? WR_PROFILE_MISMATCH : WR_PROFILE_COMPATIBLE; }
int wr_band_generate_profiles(int enabled)
{ assert(enabled==0||enabled==1); mark(3); return write_failed || (enabled && steering_write_failed) ? -1 : 0; }
static void nvram_set_int_temp(const char *key,int value)
{
 if (!strcmp(key,"reload_svc_rt")||!strcmp(key,"reload_svc_wl")) assert(value==1);
 else if (!strcmp(key,"wr_bs_apply_state")) last_state=value;
 else { assert(!strcmp(key,"wr_bs_off_confirmed"));last_off=value; }
}
#define WR_IOT_STEERING_RESTART 1
enum { WR_RADIO_ENTRY_NATIVE, WR_RADIO_ENTRY_OWNED, WR_RADIO_ENTRY_REFUSED };
static int wr_steering_restart_result;
static uint64_t wr_steering_restart_ticket, next_ticket;
static void restart_wifi_rt(int on,int reload)
{
 assert((on==0||on==1)&&!reload);mark(4);
 if(next_ticket){
  wr_steering_restart_result=WR_RADIO_ENTRY_OWNED;
  wr_steering_restart_ticket=next_ticket;
 }
}
static void restart_wifi_wl(int on,int reload) { assert((on==0||on==1)&&!reload);mark(5); }
static int is_interface_up(const char *name)
{ mark(!strcmp(name,IFNAME_2G_MAIN)?6:7); return !interface_failed; }
static int off(void *p) { (void)p;mark(2);return off_failed; }
static int active(void *p) { (void)p;mark(8);return active_failed; }
int wr_band_service_apply(struct wr_band_service_owner *owner,const char *a,const char *b,
 const struct wr_band_lifecycle_ops *ops,void *context,int enabled,struct wr_band_apply_result *r)
{
 struct wr_band_lifecycle_ops actual=*ops;
 assert(owner && !strcmp(a,IFNAME_2G_MAIN) && !strcmp(b,IFNAME_5G_MAIN));
 actual.quiesce_verified=off;actual.start_verified=active;
 int status=wr_band_lifecycle_apply(&actual,context,enabled,r);
 if(status==1){owner->pending_result=r;owner->pending_enabled=enabled;}
 return status;
}
int wr_band_service_complete(struct wr_band_service_owner *owner,
 const char *a,const char *b,int ready,struct wr_band_apply_result *r)
{
 const struct wr_band_lifecycle_ops ops={.quiesce_verified=off,.start_verified=active};
 assert(a&&b&&owner->pending_result==r);
 int status=wr_band_lifecycle_complete(&ops,NULL,owner->pending_enabled,ready,r);
 owner->pending_result=NULL;owner->pending_enabled=0;
 return status;
}
#define clock_gettime recovery_clock_gettime
__HELPER__
#undef clock_gettime
int main(void)
{
 struct wr_band_apply_result r;
 const int sequence[]={1,2,3,4,5,6,7,8};
 const int disabled_retry_sequence[]={2,3,4,5,6,7,2};
 next_ticket=73;
 assert(wr_band_apply_wifi_settings(1,1,1,&r)==1);
 assert(r.state==WR_APPLY_WAITING_RADIOS&&count==5);
 wr_band_wifi_restart_finished(72,1);
 assert(wr_wifi_owner.pending_result&&count==5);
 wr_band_wifi_restart_finished(73,1);
 assert(!wr_wifi_owner.pending_result&&last_state==WR_APPLY_RUNNING&&count==8);
 wr_band_wifi_restart_finished(73,1);
 assert(count==8);
 count=0;next_ticket=74;
 assert(wr_band_apply_wifi_settings(1,1,1,&r)==1);
 wr_band_wifi_restart_finished(74,0);
 assert(!wr_wifi_owner.pending_result&&last_state==WR_APPLY_START_ERROR&&count==6);
 count=0;next_ticket=0;wr_wifi_last_status=0;last_state=0;last_off=0;
 assert(!wr_band_apply_wifi_settings(1,1,1,&r));
 assert(count==8 && !memcmp(calls,sequence,sizeof(sequence)) && r.state==WR_APPLY_RUNNING);
 /* A later caller cannot replace the persistent result of a deferred apply. */
 wr_wifi_apply_result.state=WR_APPLY_WAITING_RADIOS;
 wr_wifi_owner.pending_result=&wr_wifi_apply_result;
 count=0;
 assert(wr_band_apply_wifi_settings(1,1,1,&r)==-1 && !count);
 assert(r.state==WR_APPLY_REJECTED && wr_wifi_apply_result.state==WR_APPLY_WAITING_RADIOS);
 assert(wr_wifi_owner.pending_result==&wr_wifi_apply_result);
 wr_wifi_owner.pending_result=NULL;
 count=0;incompatible=1;
 assert(wr_band_apply_wifi_settings(1,1,1,&r)==-1 && count==1 && r.state==WR_APPLY_REJECTED);
 count=0;incompatible=0;write_failed=-1;
 assert(wr_band_apply_wifi_settings(1,1,1,&r)==-1 && count==3 && r.state==WR_APPLY_PROFILE_ERROR && r.off_confirmed);
 count=0;write_failed=0;interface_failed=1;
 assert(wr_band_apply_wifi_settings(1,1,1,&r)==-1 && r.state==WR_APPLY_START_ERROR);
 assert(calls[count-1]==2 && r.off_confirmed);
 assert(strstr(diagnostic,"2.4 GHz Main is down at restart verification (ra0)"));
 count=0;interface_failed=0;
 assert(!wr_band_apply_wifi_settings(0,0,0,&r) && r.off_confirmed);
 assert(count==5 && calls[0]==2 && calls[1]==3 && calls[2]==4 && calls[3]==5 && calls[4]==2);
 count=0;
 assert(wr_band_apply_wifi_settings(1,0,1,&r)==-1 && !count);
 assert(wr_band_apply_wifi_settings(0,2,1,&r)==-1 && !count);
 wr_wifi_applying=1;
 assert(wr_band_apply_wifi_settings(0,1,1,&r)==-1 && !count);
 wr_wifi_applying=0;
 assert(!wr_band_handle_wifi_restart(0,1) && !count);
 requested=1;incompatible=1;
 diagnostic_count=0;
 assert(wr_band_handle_wifi_restart(0,1)==1);
 assert(diagnostic_count==1 && strstr(diagnostic,"profile=-3") && strstr(diagnostic,"off_confirmed=1"));
 assert(calls[0]==1 && calls[1]==2 && calls[count-1]==2);
 for (int i=0;i<count;++i) assert(calls[i]!=8);
 count=0;diagnostic_count=0;
 assert(wr_band_handle_wifi_restart(0,0)==1);
 assert(diagnostic_count==1 && strstr(diagnostic,"radio2g=0") && strstr(diagnostic,"profile=0"));
 for (int i=0;i<count;++i) assert(calls[i]!=8);
 count=0;requested=0;
 wr_wifi_last_status=-1;off_failed=-1;
 assert(wr_band_handle_wifi_restart(0,1)==1);
 assert(count==1 && calls[0]==2 && wr_wifi_last_status==-1 && !last_off);
 count=0;off_failed=0;
 assert(wr_band_handle_wifi_restart(0,1)==1);
 assert(count==7 && !memcmp(calls,disabled_retry_sequence,sizeof(disabled_retry_sequence)) && !wr_wifi_last_status && last_off);
 count=0;
 assert(!wr_band_wifi_shutdown() && !count);
 wr_wifi_owner.pid=42;stop_failed=-1;
 assert(wr_band_wifi_shutdown()==-1 && count==1 && calls[0]==9 && wr_wifi_owner.pid==42);
 count=0;stop_failed=0;
 assert(!wr_band_wifi_shutdown() && count==1 && !wr_wifi_owner.pid);
 count=0;
 assert(!wr_band_wifi_startup() && !count);
 requested=1;
 assert(wr_band_wifi_startup()==-1 && !count);
 assert(last_state==WR_APPLY_PROFILE_ERROR && !last_off);
 /* Simulate a fresh boot after the shutdown scenario above. */
 wr_wifi_shutting_down=0;
 boot_ready=1;incompatible=0;
 assert(!wr_band_wifi_prepare_boot() && wr_wifi_boot_steering);
 count=0;interface_failed=1;
 assert(!wr_band_wifi_startup() && count==1 && calls[0]==6);
 assert(last_state==WR_APPLY_WAITING_RADIOS && !recovery_starts);
 assert(wr_band_wifi_boot_pending());
 count=0;interface_failed=0;
 assert(!wr_band_wifi_startup() && count==2 && calls[0]==6 && calls[1]==7);
 assert(last_state==WR_APPLY_RUNNING && !last_off && recovery_starts==1);
 assert(!wr_band_wifi_boot_pending());
 /* Preserve shutdown suppression for the child-exit cases below. */
 wr_wifi_shutting_down=1;
 recovery_starts=0;
 wr_wifi_owner.pid=42;
 wr_band_wifi_child_exit(99,0);
 wr_band_wifi_refresh_exit_status();
 assert(last_state==WR_APPLY_RUNNING && wr_wifi_owner.pid==42);
 /* Lost owner must not hide the exit of the daemon we spawned. */
 wr_wifi_last_owner_pid=42;
 wr_wifi_owner.pid=0;
 diagnostic_count=0;
 wr_band_wifi_child_exit(42,0);
 wr_band_wifi_refresh_exit_status();
 assert(diagnostic_count==1 && strstr(diagnostic,"clean=1"));
 assert(last_state==WR_APPLY_OFF_CONFIRMED && last_off && !wr_wifi_last_owner_pid);
 wr_wifi_owner.pid=42;
 wr_band_wifi_child_exit(42,0);
 diagnostic_count=0;
 wr_band_wifi_refresh_exit_status();
 assert(diagnostic_count==1 && strstr(diagnostic,"clean=1"));
 wr_band_wifi_refresh_exit_status();
 assert(diagnostic_count==1);
 assert(last_state==WR_APPLY_OFF_CONFIRMED && last_off && wr_wifi_owner.pid==42);
 wr_band_wifi_child_exit(42,3<<8);
 wr_band_wifi_refresh_exit_status();
 assert(strstr(diagnostic,"clean=0") && strstr(diagnostic,"off_confirmed=0"));
 assert(strstr(diagnostic,"exit=3 signal=0"));
 assert(last_state==WR_APPLY_OFF_UNVERIFIED && !last_off && wr_wifi_owner.pid==42);
 wr_band_wifi_child_exit(42,15);
 wr_band_wifi_refresh_exit_status();
 assert(strstr(diagnostic,"exit=-1 signal=15"));
 assert(last_state==WR_APPLY_OFF_UNVERIFIED && !last_off);
 wr_wifi_shutting_down=0;
 wr_wifi_owner.pending_result=&wr_wifi_apply_result;
 last_state=WR_APPLY_WAITING_RADIOS;
 wr_band_wifi_child_exit(42,1<<8);
 wr_band_wifi_refresh_exit_status();
 assert(!recovery_starts && last_state==WR_APPLY_WAITING_RADIOS);
 assert(wr_wifi_owner.pending_result==&wr_wifi_apply_result);
 wr_wifi_owner.pending_result=NULL;
 wr_band_wifi_child_exit(42,1<<8);
 wr_band_wifi_refresh_exit_status();
 assert(recovery_starts==1 && last_state==WR_APPLY_RUNNING && wr_wifi_owner.pid==43);
 wr_band_wifi_child_exit(43,1<<8);
 wr_band_wifi_refresh_exit_status();
 assert(recovery_starts==1 && last_state==WR_APPLY_OFF_UNVERIFIED);
 wr_wifi_owner.pid=0;
#ifdef WR_TEST_OFF_RECHECK
 for (int attempt=0; attempt<3; ++attempt) {
  count=0; recovery_starts=0; recovery_now=200;
  wr_wifi_retry_after=0; wr_wifi_recovery_pending=0; wr_wifi_last_owner_pid=0;
  stop_failed=-1;
  wr_wifi_recover_after_exit();
  assert(count==4 && calls[3]==9 && !recovery_starts && wr_band_wifi_boot_pending());
  recovery_now=259;
  wr_band_wifi_startup();
  assert(count==6 && !recovery_starts && wr_band_wifi_boot_pending());
  recovery_now=260; stop_failed=attempt ? -1 : 0;
  wr_band_wifi_startup();
  assert(count==10 && calls[9]==9 && recovery_starts==!attempt);
  assert(wr_band_wifi_boot_pending()==(attempt!=0));
  if (attempt) {
   recovery_now=320; stop_failed=attempt==1 ? 0 : -1;
   wr_band_wifi_startup();
   assert(count==14 && calls[13]==9 && recovery_starts==(attempt==1));
   assert(!wr_band_wifi_boot_pending());
  }
  wr_wifi_owner.pid=0;
 }
 stop_failed=0;
#endif
 count=0;write_failed=-1;
 assert(wr_band_wifi_prepare_boot()==-1 && count==3 && calls[1]==3 && calls[2]==3);
 count=0;write_failed=0;steering_write_failed=1;
 assert(!wr_band_wifi_prepare_boot() && !wr_wifi_boot_steering && count==3);
 steering_write_failed=0;
 assert(!wr_band_wifi_prepare_boot() && wr_wifi_boot_steering);
 count=0;write_failed=0;active_failed=-1;
 assert(wr_band_wifi_startup()==-1 && count==2 && calls[0]==6 && calls[1]==7);
 assert(last_state==WR_APPLY_START_ERROR && !last_off);
 count=0;active_failed=0;incompatible=1;
 assert(!wr_band_wifi_prepare_boot() && !wr_wifi_boot_steering);
 count=0;
 assert(wr_band_wifi_startup()==-1 && !count && last_state==WR_APPLY_PROFILE_ERROR);
 incompatible=0;
 puts("PASS actual rc callback ordering/failure paths with mocked radio/service operations; device behavior unverified");
 return 0;
}
'''
snapshot_mode = 'wr_band_snapshot_capture(&snapshot' in helper
if snapshot_mode:
    support = r'''
#include "wr-band-settings-snapshot.h"
#include <errno.h>
static const struct wr_band_settings_snapshot *bound_snapshot;
static int capture_failed, bind_failed, capture_calls, bind_calls, unbind_calls;
static int nvram_getall(char *data,int capacity,int temporary)
{
 const char dump[]="rt_ssid=fixture\0wl_ssid=fixture\0";
 assert(capacity==0x20000 && temporary==1);++capture_calls;
 if(capture_failed) { errno=ENOSPC;return -1; }
 memcpy(data,dump,sizeof(dump));return 0;
}
int wr_band_profile_bind_snapshot(const struct wr_band_settings_snapshot *s)
{
 ++bind_calls;assert(s && s->data && !bound_snapshot);
 if(bind_failed)return -1;
 bound_snapshot=s;return 0;
}
void wr_band_profile_unbind_snapshot(void)
{ assert(bound_snapshot);bound_snapshot=NULL;++unbind_calls; }
'''
    test=test.replace('#define IFNAME_2G_MAIN',support+'\n#define IFNAME_2G_MAIN')
    test=test.replace('{ assert((band==0||band==1) && key); return "fixture"; }',
        '{ assert(!bound_snapshot && (band==0||band==1) && key); return "fixture"; }')
    test=test.replace('{ assert(enabled==0||enabled==1); mark(3); return write_failed; }',
        '{ assert(enabled==0||enabled==1); '
        'if(bound_snapshot) assert(!strcmp(wr_band_snapshot_wlan_get(bound_snapshot,0,"ssid"),"fixture")); '
        'mark(3); return write_failed; }')
    marker=' puts("PASS actual rc callback ordering/failure paths with mocked radio/service operations; device behavior unverified");'
    extra=r'''
 assert(!bound_snapshot && capture_calls==bind_calls && bind_calls==unbind_calls);
 count=0;capture_failed=1;
 {
  int previous=bind_calls;
  assert(wr_band_apply_wifi_settings(1,1,1,&r)==-1 && count==0);
  assert(r.state==WR_APPLY_REJECTED && !r.off_confirmed && !bound_snapshot);
  assert(bind_calls==previous && !wr_wifi_applying);
 }
 count=0;capture_failed=0;bind_failed=1;
 {
  int previous=unbind_calls;
  assert(wr_band_apply_wifi_settings(1,1,1,&r)==-1 && count==0);
  assert(r.state==WR_APPLY_REJECTED && !r.off_confirmed && !bound_snapshot);
  assert(unbind_calls==previous && !wr_wifi_applying);
 }
 count=0;bind_failed=0;
 assert(!wr_band_apply_wifi_settings(1,1,1,&r) && !bound_snapshot && !wr_wifi_applying);
 puts("PASS actual snapshot capture and cleanup through Wi-Fi apply; kernel reader and hardware responses mocked");
'''
    if test.count(marker)!=1:
        raise ValueError('Snapshot fixture assertion anchor changed')
    test=test.replace(marker,extra+marker)
if 'wr_radio_snapshot = &snapshot;' in helper:
    radio_start=s.index('static const struct wr_band_settings_snapshot *wr_radio_snapshot;')
    radio_helper=s[radio_start:s.index('\n#else',radio_start)]
    anchor='int wr_band_generate_profiles(int enabled)'
    support='''static int nvram_get_int(const char *name)
{ assert(!strcmp(name,"mlme_radio_rt") || !strcmp(name,"mlme_radio_wl"));return 1; }
'''
    test=test.replace(anchor,support+radio_helper+'\n'+anchor)
    test=test.replace('rt_ssid=fixture\\0wl_ssid=fixture\\0',
                      'rt_ssid=fixture\\0wl_ssid=fixture\\0rt_guest_enable=1\\0')
    test=test.replace('static void restart_wifi_rt(int on,int reload) {',
        'static void restart_wifi_rt(int on,int reload) { '
        'assert(wr_radio_snapshot==bound_snapshot && wr_radio_snapshot); '
        'assert(!strcmp(wr_radio_wlan_get(0,"ssid"),"fixture")); '
        'assert(wr_radio_wlan_get_int(0,"guest_enable")==1); '
        'assert(wr_radio_get_int("mlme_radio_rt")==1);')
    test=test.replace('int main(void)\n{','int main(void)\n{\n (void)&wr_radio_wlan_get_int;\n (void)&wr_radio_get_int;',1)
    test=test.replace('static void restart_wifi_wl(int on,int reload) {',
        'static void restart_wifi_wl(int on,int reload) { '
        'assert(wr_radio_snapshot==bound_snapshot && wr_radio_snapshot); '
        'assert(!strcmp(wr_radio_wlan_get(1,"ssid"),"fixture"));')
    test=test.replace('assert(!bound_snapshot && capture_calls',
                      'assert(!wr_radio_snapshot && !bound_snapshot && capture_calls')
    test=test.replace('!bound_snapshot && !wr_wifi_applying',
                      '!wr_radio_snapshot && !bound_snapshot && !wr_wifi_applying')
a.output.mkdir(parents=True,exist_ok=True)
(a.output/'wifi-lifecycle-check.c').write_text(test.replace('__HELPER__', ('#define WR_TEST_OFF_RECHECK 1\n' if 'WR_RECOVERY_RECHECK_OFF' in helper else '') + helper))
for name in ['wr-band-service-owner.h','wr-band-profile-policy.h','wr-band-lifecycle.h','wr-band-lifecycle.c']:
    (a.output/name).write_bytes((rc/name).read_bytes())
if snapshot_mode:
    for name in ['wr-band-settings-snapshot.c','wr-band-settings-snapshot.h']:
        (a.output/name).write_bytes((rc/name).read_bytes())

