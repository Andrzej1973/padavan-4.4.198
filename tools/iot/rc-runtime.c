#define _GNU_SOURCE
#include <signal.h>
#include <poll.h>
#include <time.h>
#include <unistd.h>
#include <string.h>
#include <stdint.h>
#include "rc-runtime.h"
#include "radio-off-owner.h"
#include "radio-on-owner.h"
#include "cold-on-scheduler.h"
#include "rc-boot.h"
#include "rc-normal-shutdown.h"
#include "radio-off-followup.h"
#include "rc-shutdown-admission.h"
#include "control-channel.h"
#include "config-save-server.h"
#include "config-edit-server.h"
#include "rc-backend.h"
#include "rc-physical-stop.h"
#include "restart-scheduler.h"
#include "status-endpoint.h"
#include "restart-entry.h"
#include <syslog.h>
#ifndef WR_IOT_RUNTIME_UID
#define WR_IOT_RUNTIME_UID 0
#endif
static struct wr_iot_status_endpoint endpoint;
static int initialized,listening,disabled;
static unsigned long long next_init;
static unsigned long long next_progress;
#ifdef USE_WR_BAND_STEERING_PROFILE
#include "wr-band-wifi-lifecycle.h"
static unsigned long long next_steering_boot_check;
#endif
static struct wr_iot_rc_view_hooks view_hooks;
static pid_t view_owner;
static int view_bound(void)
{return view_owner==getpid()&&view_hooks.init&&view_hooks.ready_fd&&view_hooks.delay_ms&&view_hooks.step;}
int wr_iot_rc_runtime_register_view(const struct wr_iot_rc_view_hooks *hooks)
{
 if(!hooks||!hooks->init||!hooks->ready_fd||!hooks->delay_ms||!hooks->step||view_owner||initialized||
    wr_iot_rc_shutdown.active||wr_iot_rc_shutdown.pending||
    wr_iot_rc_shutdown.radio_on_owned||wr_iot_rc_shutdown.radio_off_owned)return 0;
 view_hooks=*hooks;view_owner=getpid();return 1;
}
static struct wr_iot_radio_off_owner radio_off_owner;
static int radio_off_reload,radio_off_redispatch;
static struct wr_iot_off_followup radio_off_followup;
static struct wr_iot_physical_stop_request radio_off_receipt;
static int radio_off_receipt_valid;
#if WR_IOT_SAVED_CONFIG_SNAPSHOT_PREPARED == 1
static struct wr_iot_restart_profile_receipt radio_off_profile_receipt;
int wr_iot_rc_radio_off_profile_current(const struct wr_iot_physical_stop_request *expected)
{
 unsigned char before[64],after[64];
 return radio_off_receipt_valid&&!radio_off_owner.owner&&!radio_off_followup.owner&&
  wr_iot_physical_stop_request_encode(before,sizeof(before),expected)&&
  wr_iot_physical_stop_request_encode(after,sizeof(after),&radio_off_receipt)&&
  !memcmp(before,after,sizeof(before))&&
  wr_iot_restart_profile_receipt_current(&radio_off_profile_receipt);
}
#endif
#include "radio-on-release-runtime.h"
#if WR_IOT_SAVED_CONFIG_SNAPSHOT_PREPARED == 1
int wr_iot_rc_radio_on_rollback_receipt(const struct wr_iot_on_generation *g)
{
 const struct wr_iot_on_admission *a;unsigned char before[64],after[64];
 if(!g||g->owner!=getpid()||g->busy||g->main_may_have_started||
    g->phase!=WR_ON_GEN_RESTORED||!g->admission||!radio_off_receipt_valid||
    !wr_iot_generation_config_owned(&g->config_revision)||
    !wr_iot_rc_shutdown.active||!wr_iot_rc_shutdown.radio_off_owned||
    !wr_iot_rc_shutdown.radio_on_owned)return 0;
 a=g->admission;
 if(a->owner!=getpid()||a->busy!=1||a->guard!=1||a->phase!=WR_ON_ADMISSION_CAPTURED||
    a->fence.owner!=getpid()||a->fence.level!=1||
    !wr_iot_physical_stop_request_encode(before,sizeof(before),&a->released)||
    !wr_iot_physical_stop_request_encode(after,sizeof(after),&radio_off_receipt)||
    memcmp(before,after,sizeof(before)))return 0;
 return wr_iot_restart_profile_receipt_restored(&radio_off_profile_receipt,&a->profile);
}
#endif
int wr_iot_rc_radio_off_receipt(struct wr_iot_physical_stop_request *out)
{
 if(!out)return 0;
 memset(out,0,sizeof(*out));
 /* Publication precedes guard release, but a new ON may consume it only
  * after the spent OFF fence owner has been retired by its next RC window. */
 if(!radio_off_receipt_valid||radio_off_owner.owner||radio_off_followup.owner)return 0;
 *out=radio_off_receipt;return 1;
}
static int radio_off_pending(void)
{return radio_off_owner.owner==getpid()||radio_off_followup.phase==WR_OFF_FOLLOWUP_DONE;}
int wr_iot_rc_radio_off_begin(const struct wr_iot_control_request *off,int reload)
{
 if((reload!=0&&reload!=1)||(wr_iot_rc_shutdown.radio_on_owned&&!wr_iot_radio_on_off_ready())||radio_off_receipt_valid||radio_off_owner.owner||radio_off_owner.busy||radio_off_followup.owner||
    radio_off_followup.phase!=WR_OFF_FOLLOWUP_IDLE||radio_off_redispatch||wr_iot_rc_shutdown.radio_off_owned)return 0;
 if(!wr_iot_radio_off_begin(&radio_off_owner,off))return 0;
 wr_iot_rc_shutdown.radio_off_owned=1;radio_off_reload=reload;return 1;
}
/* Composed 2.4 GHz restart: OFF phase, then ON phase, then one report. */
static struct {pid_t owner;int on,reload;uint64_t ticket;} compose;
static void compose_finish(int completed)
{
 uint64_t ticket=compose.ticket;
 syslog(LOG_NOTICE,"MT7603 composed restart: %s",completed?"completed":"failed");
 memset(&compose,0,sizeof(compose));
#ifdef USE_WR_BAND_STEERING_PROFILE
 wr_band_wifi_restart_finished(ticket,completed&&!wr_iot_rc_normal_shutdown_pending());
#else
 (void)ticket;
#endif
}
int wr_iot_rc_restart_compose_begin(const struct wr_iot_control_request *off,int reload)
{
 if(!off||(reload!=0&&reload!=1)||compose.owner)return 0;
 /* OFF never regenerates: the saved ON below owns the profile reload. */
 if(!wr_iot_rc_radio_off_begin(off,0))return 0;
 compose.owner=getpid();compose.reload=reload;
 compose.ticket=wr_iot_rc_physical_restart_ticket_assign();
 syslog(LOG_NOTICE,"MT7603 composed restart: OFF, then saved ON reload=%d",reload);
 return 1;
}
static void compose_on(void)
{
 enum wr_iot_radio_entry_result r;
 if(compose.owner!=getpid()||compose.on)return;
 r=wr_iot_radio_on_entry(1,compose.reload);
 syslog(LOG_NOTICE,"MT7603 composed restart: saved ON %s",r==WR_RADIO_ENTRY_OWNED?"accepted":"refused");
 if(r==WR_RADIO_ENTRY_OWNED)compose.on=1;
 else compose_finish(0);
}
static int radio_off_publish_prepare(const struct wr_iot_off_followup *s,void *context)
{
 (void)context;
 if(s!=&radio_off_followup||s->owner!=getpid()||s->finish_published||
    radio_off_receipt_valid||s->released.action!=WR_STOP_RELEASE||
    !wr_iot_physical_stop_request_valid(&s->released))return 0;
#if WR_IOT_SAVED_CONFIG_SNAPSHOT_PREPARED == 1
 if(!wr_iot_restart_profile_receipt_current(&s->profile_receipt))return 0;
#endif
 return 1;
}
static void radio_off_publish(const struct wr_iot_off_followup *s,void *context)
{
 (void)context;
#if WR_IOT_SAVED_CONFIG_SNAPSHOT_PREPARED == 1
 radio_off_profile_receipt=s->profile_receipt;
#endif
 radio_off_receipt=s->released;radio_off_receipt_valid=1;
}
static void radio_off_continue(void)
{
 if(radio_off_followup.phase==WR_OFF_FOLLOWUP_DONE){
  if(radio_off_owner.owner||radio_off_owner.busy||radio_off_followup.busy||
     radio_off_followup.finish_guard||radio_off_followup.finish_fence.owner||
     radio_off_followup.finish_fence.level||radio_off_followup.off||radio_off_followup.finish_off||
     radio_off_followup.profile.baseline.active||radio_off_followup.profile.baseline.files.count||
     wr_iot_rc_shutdown.radio_off_owned||wr_iot_rc_shutdown.active||wr_iot_rc_shutdown.pending)return;
  if(radio_off_followup.released.action!=WR_STOP_RELEASE||
     !wr_iot_physical_stop_request_valid(&radio_off_followup.released))return;
  {
   unsigned char before[64],after[64];
   if(!radio_off_followup.finish_published||!radio_off_receipt_valid||
      radio_off_followup.finish_prepare!=radio_off_publish_prepare||
      radio_off_followup.finish_publish!=radio_off_publish||radio_off_followup.finish_context||
      !wr_iot_physical_stop_request_encode(before,sizeof(before),&radio_off_followup.released)||
      !wr_iot_physical_stop_request_encode(after,sizeof(after),&radio_off_receipt)||
      memcmp(before,after,sizeof(before)))return;
  }
  memset(&radio_off_followup,0,sizeof(radio_off_followup));radio_off_reload=0;radio_off_redispatch=1;
  /* Receipt published and OFF retired: the composed restart turns ON now,
   * before mailbox redispatch can admit other work. */
  if(compose.owner==getpid()&&!compose.on)compose_on();
  return;
 }
 if(radio_off_owner.owner!=getpid())return;
 if(!radio_off_owner.result){(void)wr_iot_radio_off_step(&radio_off_owner,radio_off_reload);return;}
 if(radio_off_owner.result!=1){
  /* Failed OFF stays retained as before; report the composed restart once. */
  if(compose.owner==getpid()&&!compose.on)compose_finish(0);
  return;
 }
 if(radio_off_followup.phase==WR_OFF_FOLLOWUP_FINAL_PENDING||radio_off_followup.phase==WR_OFF_FOLLOWUP_FINALIZING){
  if(wr_iot_off_followup_bind_publisher(&radio_off_followup,radio_off_publish_prepare,radio_off_publish,NULL))
   (void)wr_iot_off_followup_finish(&radio_off_followup,&radio_off_owner);
  return;
 }

 if(!radio_off_followup.owner)(void)wr_iot_off_followup_begin(&radio_off_followup,&radio_off_owner);
 else (void)wr_iot_off_followup_step(&radio_off_followup);
}
static int runtime_observed(const struct wr_iot_control_result *result)
{
 if(result&&result->state==WR_IOT_RESULT_APPLIED&&wr_iot_rc_edit_observed(result))return 1;
 if(result&&(result->state==WR_IOT_RESULT_SAVED_FLASH||result->state==WR_IOT_RESULT_STORED_RAM)){
  if(wr_iot_rc_edit_observed(result))return 1;
  if(wr_iot_rc_save_observed(result))return 1;
  if(result->state==WR_IOT_RESULT_SAVED_FLASH)return 0;
 }
 return wr_iot_rc_backend_observed(result);
}
static unsigned long long runtime_ms(void)
{struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t)||t.tv_sec<=0)return 0;return (unsigned long long)t.tv_sec*1000+(unsigned long long)t.tv_nsec/1000000;}
static void runtime_init(void)
{
 struct wr_iot_mailbox m;unsigned long long now=runtime_ms();
 if(listening||disabled)return;
 if(!initialized){initialized=1;wr_iot_status_endpoint_init(&endpoint);}
 if(geteuid()!=WR_IOT_RUNTIME_UID){disabled=1;return;}
 if(!now||(next_init&&now<next_init))return;
 /* A transient filesystem/socket error must not disable status forever.
  * Keep retries bounded; existing foreign endpoints remain untouched. */
 next_init=now+1000;
 wr_iot_mailbox_init(&m);
 if(!wr_iot_mailbox_open(&m,WR_IOT_CONTROL_DIRECTORY,1))return;
 wr_iot_mailbox_close(&m);
 listening=wr_iot_status_endpoint_listen(&endpoint,WR_IOT_CONTROL_DIRECTORY,WR_IOT_RUNTIME_UID);
}

void wr_iot_rc_wait(const sigset_t *wait_mask,const volatile int *notification,
 const volatile int *alarm)
{
 sigset_t blocked,previous;struct pollfd p[2];struct timespec delay,*timeout=NULL;
 unsigned long long now;int pending,fd;unsigned int view_delay;
 if(!wait_mask||!notification||!alarm)return;
 sigemptyset(&blocked);sigaddset(&blocked,SIGUSR1);sigaddset(&blocked,SIGALRM);
 /* Atomic flag-check/wait transition: pending signals are delivered by ppoll
  * under the vendor's supplied wait mask, not lost between test and sleep. */
 if(sigprocmask(SIG_BLOCK,&blocked,&previous))return;
 if((*notification||*alarm)&&!wr_iot_rc_normal_shutdown_pending())goto done;
 runtime_init();if(view_bound())view_hooks.init();
 pending=radio_off_redispatch||radio_off_pending()||wr_iot_cold_on_pending()||wr_iot_radio_on_pending()||wr_iot_rc_pending()||wr_iot_rc_physical_pending()||wr_iot_restart_scheduler_pending()||wr_iot_rc_normal_shutdown_pending()||wr_iot_rc_boot_pending();now=runtime_ms();
 fd=wr_iot_status_endpoint_ready_fd(&endpoint);
 p[0]=(struct pollfd){fd,POLLIN,0};
 p[1]=(struct pollfd){view_bound()?view_hooks.ready_fd():-1,POLLIN,0};
 if(pending||endpoint.connection>=0){
  unsigned long long ms=100;
  if(pending&&now&&now>=next_progress)ms=0;
  else if(pending&&now&&next_progress-now<ms)ms=next_progress-now;
  delay.tv_sec=0;delay.tv_nsec=(long)ms*1000000;timeout=&delay;
 }
 if(!listening&&!disabled){
  unsigned long long ms=1000;
  if(now&&next_init>now)ms=next_init-now;
  if(ms>1000)ms=1000;
  if(!timeout||(unsigned long long)delay.tv_nsec/1000000>ms){
   delay.tv_sec=(time_t)(ms/1000);delay.tv_nsec=(long)(ms%1000)*1000000;timeout=&delay;
  }
 }
 view_delay=view_bound()?view_hooks.delay_ms():0;
 if(view_delay){
  if(view_delay>1000)view_delay=1000;
  if(!timeout||(unsigned long long)delay.tv_sec*1000+(unsigned long long)delay.tv_nsec/1000000>view_delay){
   delay.tv_sec=(time_t)(view_delay/1000);delay.tv_nsec=(long)(view_delay%1000)*1000000;timeout=&delay;
  }
 }
#ifdef USE_WR_BAND_STEERING_PROFILE
 if(now&&wr_band_wifi_boot_pending()&&!wr_iot_rc_normal_shutdown_pending()){
  unsigned long long ms=next_steering_boot_check>now?next_steering_boot_check-now:0;
  if(!timeout||(unsigned long long)delay.tv_sec*1000+(unsigned long long)delay.tv_nsec/1000000>ms){
   delay.tv_sec=(time_t)(ms/1000);delay.tv_nsec=(long)(ms%1000)*1000000;timeout=&delay;
  }
 }
#endif
 (void)ppoll(p,2,timeout,wait_mask);
 if((*notification||*alarm)&&!wr_iot_rc_normal_shutdown_pending())goto done;
 (void)wr_iot_status_endpoint_step(&endpoint,runtime_observed);
 if(view_bound())view_hooks.step();
 now=runtime_ms();
#ifdef USE_WR_BAND_STEERING_PROFILE
 if(now&&now>=next_steering_boot_check&&!*notification&&!*alarm&&
    !wr_iot_rc_normal_shutdown_pending()&&wr_band_wifi_boot_pending()){
  next_steering_boot_check=now+1000;
  (void)wr_band_wifi_startup();
 }
#endif
 if((radio_off_redispatch||radio_off_pending()||wr_iot_cold_on_pending()||wr_iot_radio_on_pending()||wr_iot_rc_pending()||wr_iot_rc_physical_pending()||wr_iot_restart_scheduler_pending()||wr_iot_rc_normal_shutdown_pending()||wr_iot_rc_boot_pending())&&now&&now>=next_progress){
  next_progress=now+100;
  if(wr_iot_rc_normal_shutdown_deadline_step()){}
  else if(radio_off_pending())radio_off_continue();
  else if(wr_iot_cold_on_pending()){
   if(wr_iot_cold_on_step()==1&&wr_iot_cold_on_retire())radio_off_redispatch=1;
  }
  else if(wr_iot_radio_on_pending()){
   int step=wr_iot_radio_on_step();
   if(step==1&&wr_iot_radio_on_retire()){
    radio_off_redispatch=1;
    if(compose.owner==getpid()&&compose.on)compose_finish(1);
   }
   else if(step==-1&&compose.owner==getpid()&&compose.on)compose_finish(0);
  }
  /* Drain existing owners before reboot, but leave fresh mailbox work queued. */
  else if(radio_off_redispatch&&!wr_iot_rc_normal_shutdown_pending()){
   radio_off_redispatch=0;(void)wr_iot_rc_dispatch();
  }
  else if(wr_iot_rc_physical_pending()){
   wr_iot_rc_physical_step();
#ifdef USE_WR_BAND_STEERING_PROFILE
   wr_band_wifi_restart_finished(wr_iot_rc_physical_failed_restart_ticket(),0);
#endif
  }
  else if(wr_iot_restart_scheduler_pending()){
   if(wr_iot_restart_scheduler_step()!=0){
    uint64_t ticket;
    int retired=wr_iot_restart_scheduler_retire_ticket(&ticket);
    if(retired){
     radio_off_redispatch=1;
#ifdef USE_WR_BAND_STEERING_PROFILE
     wr_band_wifi_restart_finished(ticket,retired==WR_RESTART_COMPLETED&&
                                 !wr_iot_rc_normal_shutdown_pending());
#endif
    }
   }
  }
  else if(wr_iot_rc_pending())(void)wr_iot_rc_continue();
  else if(wr_iot_rc_normal_shutdown_pending())(void)wr_iot_rc_normal_shutdown_step();
  else if(wr_iot_rc_boot_pending()){
   if(wr_iot_rc_boot_step())radio_off_redispatch=1;
  }
 }
 done:(void)sigprocmask(SIG_SETMASK,&previous,NULL);
}
