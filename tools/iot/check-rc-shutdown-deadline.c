/* Host fixture for the bounded reboot deferral in rc-normal-shutdown.c.
 * Physical OFF is stubbed: this proves only the deadline and the stock
 * replay handoff through the real signal admission, not device shutdown. */
#define _GNU_SOURCE
#include <assert.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <syslog.h>
#include <time.h>
static long long fake_now=100;static int clock_fail,errors,stock;
static int fake_clock(clockid_t clock,struct timespec *out){
 assert(clock==CLOCK_MONOTONIC);if(clock_fail)return -1;
 out->tv_sec=(time_t)fake_now;out->tv_nsec=0;return 0;
}
static void fake_syslog(int priority,const char *format,...){
 char text[512];va_list args;
 va_start(args,format);vsnprintf(text,sizeof(text),format,args);va_end(args);
 if(priority==LOG_ERR){
  assert(strstr(text,"did not finish within 60 s")&&strstr(text,"continuing stock shutdown"));
  errors++;
 }
}
#define clock_gettime fake_clock
#define syslog fake_syslog
#include "rc-shutdown-admission.h"
struct wr_iot_rc_shutdown_admission wr_iot_rc_shutdown;
#include "rc-normal-shutdown.c"
#undef syslog
#undef clock_gettime
int wr_iot_rc_physical_begin_routed_shutdown(const struct wr_iot_control_request *r){(void)r;return 0;}
int wr_iot_rc_physical_pending(void){return 0;}
void wr_iot_rc_physical_step(void){}
int wr_iot_rc_physical_off_failed(const char *id,unsigned long long created){(void)id;(void)created;return 0;}
int wr_iot_rc_physical_shutdown_release_cleanup(const char *id,unsigned long long created,
 void (*cleanup)(void *),void *context){(void)id;(void)created;(void)cleanup;(void)context;return 0;}
int wr_iot_radio_on_off_ready(void){return 0;}
static void handler(int sig){if(!wr_iot_rc_shutdown_note(sig))stock++;}
static void reset(void){
 memset(&wr_iot_rc_shutdown,0,sizeof(wr_iot_rc_shutdown));
 memset(&normal_shutdown,0,sizeof(normal_shutdown));
 deferred_since=0;errors=stock=clock_fail=0;fake_now=100;
}
int main(void){
 struct sigaction action={0};
 action.sa_handler=handler;sigemptyset(&action.sa_mask);
 assert(!sigaction(SIGTERM,&action,NULL));
 /* Nothing deferred: no clock start, no handoff. */
 reset();assert(!wr_iot_rc_normal_shutdown_deadline_step()&&!deferred_since);
 /* Routed reboot stuck behind an OFF owner: hand off at exactly 60 s. */
 reset();wr_iot_rc_shutdown.normal_route_armed=1;wr_iot_rc_shutdown.radio_off_owned=1;
 assert(!raise(SIGTERM)&&!stock&&wr_iot_rc_shutdown.normal_route_requested==SIGTERM);
 assert(!wr_iot_rc_normal_shutdown_deadline_step()&&deferred_since==100);
 fake_now=159;assert(!wr_iot_rc_normal_shutdown_deadline_step()&&!stock);
 fake_now=160;assert(wr_iot_rc_normal_shutdown_deadline_step());
 assert(stock==1&&errors==1&&wr_iot_rc_shutdown.replay_delivered);
 assert(!wr_iot_rc_normal_shutdown_deadline_step()&&stock==1);
 /* Mailbox transaction active (OFF continuation), route not armed. */
 reset();wr_iot_rc_shutdown.active=1;
 assert(!raise(SIGTERM)&&!stock&&wr_iot_rc_shutdown.pending==SIGTERM);
 assert(!wr_iot_rc_normal_shutdown_deadline_step());
 fake_now=170;assert(wr_iot_rc_normal_shutdown_deadline_step()&&stock==1&&errors==1);
 /* Open radio-stop fence: SIGTERM blocked and queued in the kernel (#1694).
  * The handoff must unblock it so the stock path really runs. */
 reset();wr_iot_rc_shutdown.active=1;
 {
  sigset_t block,pending;sigemptyset(&block);sigaddset(&block,SIGTERM);
  assert(!sigprocmask(SIG_BLOCK,&block,NULL));
  assert(!raise(SIGTERM)&&!stock&&!sigpending(&pending)&&sigismember(&pending,SIGTERM)==1);
  wr_iot_rc_shutdown.pending=SIGTERM;
  assert(!wr_iot_rc_normal_shutdown_deadline_step());
  fake_now=160;assert(wr_iot_rc_normal_shutdown_deadline_step());
  assert(stock==1&&errors==1&&wr_iot_rc_shutdown.replay_delivered);
  assert(!sigpending(&pending)&&sigismember(&pending,SIGTERM)==0);
  assert(!sigprocmask(SIG_BLOCK,NULL,&block)&&sigismember(&block,SIGTERM)==0);
 }
 /* A normal completion that already published replay is left alone. */
 reset();wr_iot_rc_shutdown.normal_route_armed=1;wr_iot_rc_shutdown.normal_route_requested=SIGTERM;
 wr_iot_rc_shutdown.replay_signal=SIGTERM;
 fake_now=1000;assert(!wr_iot_rc_normal_shutdown_deadline_step()&&!deferred_since&&!errors);
 /* Request cleared before the bound restarts the clock later. */
 reset();wr_iot_rc_shutdown.active=1;wr_iot_rc_shutdown.pending=SIGTERM;
 assert(!wr_iot_rc_normal_shutdown_deadline_step()&&deferred_since==100);
 wr_iot_rc_shutdown.pending=0;fake_now=150;
 assert(!wr_iot_rc_normal_shutdown_deadline_step()&&!deferred_since);
 wr_iot_rc_shutdown.pending=SIGTERM;fake_now=200;
 assert(!wr_iot_rc_normal_shutdown_deadline_step()&&deferred_since==200);
 fake_now=259;assert(!wr_iot_rc_normal_shutdown_deadline_step()&&!stock);
 /* No clock: never hand off on an unknown elapsed time. */
 reset();wr_iot_rc_shutdown.active=1;wr_iot_rc_shutdown.pending=SIGTERM;clock_fail=1;
 assert(!wr_iot_rc_normal_shutdown_deadline_step()&&!deferred_since&&!stock);
 puts("PASS bounded reboot deferral: 60 s routed and active-transaction handoff through stock replay, blocked fence signal released,completed replay untouched, cleared request restarts the bound, no clock no handoff; physical OFF stubbed");
 return 0;
}
