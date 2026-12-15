#include "initial-shutdown-owner.h"
#include <syslog.h>
#include "initial-off.h"
#include <time.h>
#include <net/if.h>
#include "dns-activation.h"
#include "bridge.h"
#include <string.h>
#include "control-channel.h"
#include "rc-backend.h"
#include "rc-normal-shutdown.h"
#include "config-backend.h"
#include "rc-quiesce.h"
#include "rebind-owner.h"
#include "activation-observe.h"
#include "service-guard.h"
#include "rc-shutdown-admission.h"
#include "radio-stop-contract.h"
#include "precreated-entropy.h"
static struct wr_iot_activation_owner backend;
static struct wr_iot_rebind_owner rebind;
static struct wr_iot_initial_off physical_initial;
static int initial_restart_retained(void);
int wr_iot_rc_boot_idle(void)
{
 if(initial_restart_retained()){return 0;}
 return !rebind.owner&&!backend.busy&&!backend.start.owner&&!backend.stop.owner&&
  !backend.start.admission.snapshot.active&&!backend.start.admission.snapshot.token&&
  ((!backend.owner&&backend.phase==WR_IOT_OWNER_IDLE)||
   (backend.owner==getpid()&&backend.phase==WR_IOT_OWNER_INITIAL_OFF));
}
/* Only fully completed OFF contexts may retire. The old legacy OFF is
 * dormant provenance, never copied; new runner starts at its final address. */
static enum wr_iot_result_state rebind_reopen(const struct wr_iot_control_request *request,
 const struct wr_iot_rc_mode *mode)
{
 struct wr_iot_control_result result={0};
 struct wr_iot_driver_closed_result closed={0};
 struct wr_iot_reopen_witness witness={0};int admitted;
 if(rebind.owner!=getpid()||rebind.busy||rebind.phase!=WR_REBIND_OWNER_OFF||
    wr_iot_rc_shutdown.pending||request->request.enabled!=1||!request->created||
    !memchr(request->id,0,sizeof(request->id))||!wr_iot_control_id(request->id)||
    !strcmp(request->id,rebind.start.input.id)||!strcmp(request->id,rebind.stop.id)||
    request->created<rebind.start.input.created||request->created<rebind.stop.created)
  return WR_IOT_RESULT_REJECTED;
 if(backend.busy||
    !((!backend.owner&&backend.phase==WR_IOT_OWNER_IDLE&&!backend.start.owner&&!backend.stop.owner)||
      (backend.owner==getpid()&&backend.phase==WR_IOT_OWNER_OFF&&
       backend.start.owner==getpid()&&backend.start.phase==WR_IOT_RUN_STOPPED&&
       !backend.start.busy&&backend.stop.owner==getpid()&&!backend.stop.busy&&backend.stop.complete&&
       backend.stop.active==&backend.start&&backend.stop.stop.phase==WR_IOT_STOP_COMPLETE&&
       backend.stop.stop.close.phase==WR_IOT_CLOSE_OWNER_RELEASED))||
    backend.start.admission.snapshot.active||backend.start.admission.snapshot.token||
    backend.stop.stop.guard||backend.stop.stop.disable.services.settings.active||
    backend.stop.stop.disable.services.settings.token||backend.stop.stop.disable.radio.active||
    backend.stop.stop.disable.radio.files.count||
    rebind.stop.stop.disable.radio.active||rebind.stop.stop.disable.radio.files.count)
  return WR_IOT_RESULT_RECOVERY;
 memcpy(result.id,rebind.stop.id,sizeof(result.id));result.created=rebind.stop.created;
 result.state=WR_IOT_RESULT_APPLIED;
 if(!wr_iot_rebind_owner_closed(&rebind,&result,&closed))return WR_IOT_RESULT_RECOVERY;
 witness.owner=getpid();witness.valid=1;witness.attempt=rebind.start.open.attempt;
 witness.open_token=closed.open_token;witness.close_serial=closed.close_serial;
 if(!wr_iot_reopen_witness_current(&witness))return WR_IOT_RESULT_RECOVERY;
 /* Both prior contexts are now completed and unowned. Do not copy either
  * runner/stop/snapshot. Keep rebind routing until the new runner claims. */
 memset(&backend,0,sizeof(backend));
 admitted=wr_iot_start_runner_begin_reopen(&backend.start,request,
  mode->router,mode->radio,mode->mode,&witness);
 if(!backend.start.owner)return WR_IOT_RESULT_REJECTED;
 backend.owner=getpid();
 backend.phase=backend.start.phase==WR_IOT_RUN_REJECTED?WR_IOT_OWNER_REJECTED:WR_IOT_OWNER_START;
 memset(&rebind,0,sizeof(rebind));
 return !admitted&&backend.phase==WR_IOT_OWNER_REJECTED?
  WR_IOT_RESULT_REJECTED:WR_IOT_RESULT_RECOVERY;
}
enum wr_iot_result_state wr_iot_activation_execute(const struct wr_iot_control_request *request)
{
 if(initial_restart_retained()){return WR_IOT_RESULT_RECOVERY;}
 struct wr_iot_rc_mode mode={0};enum wr_iot_result_state result;
 int guard;
 if(!request||request->operation!=WR_IOT_OPERATION_RUNTIME)return WR_IOT_RESULT_REJECTED;
 if(wr_iot_rc_shutdown.radio_off_owned||wr_iot_rc_shutdown.radio_on_owned)return WR_IOT_RESULT_RECOVERY;
 if(!wr_iot_rc_shutdown.active)return WR_IOT_RESULT_RECOVERY;
 /* Never let a failed new mode observation turn an already retained recovery
  * into a terminal rejection. Only continuation can advance that owner. */
 if((rebind.owner&&(rebind.phase==WR_REBIND_OWNER_START||rebind.phase==WR_REBIND_OWNER_STOP))||
    backend.phase==WR_IOT_OWNER_START||backend.phase==WR_IOT_OWNER_STOP)
  return WR_IOT_RESULT_RECOVERY;
 guard=wr_iot_service_guard_enter(1);if(guard!=1)return WR_IOT_RESULT_REJECTED;
 if(request->request.enabled==1&&wr_iot_rc_mode_read(&mode)!=1){
  wr_iot_service_guard_leave(guard);return WR_IOT_RESULT_REJECTED;
 }
 if(rebind.owner&&rebind.phase==WR_REBIND_OWNER_OFF&&request->request.enabled==1)
  result=rebind_reopen(request,&mode);
 else result=rebind.owner?wr_iot_rebind_owner_execute(&rebind,request):
  wr_iot_activation_owner_execute(&backend,request,mode.router,mode.radio,mode.mode);
 wr_iot_service_guard_leave(guard);return result;
}
enum wr_iot_result_state wr_iot_activation_continue(const char *id,unsigned long long created)
{
 if(initial_restart_retained()){return WR_IOT_RESULT_RECOVERY;}
 return rebind.owner?wr_iot_rebind_owner_continue(&rebind,id,created):
  wr_iot_activation_owner_continue(&backend,id,created);
}
int wr_iot_rc_backend_observed(const struct wr_iot_control_result *result)
{
 if(result&&result->state==WR_IOT_RESULT_STORED_RAM)return wr_iot_rc_config_observed(result);
 if(initial_restart_retained()){return 0;}
 return rebind.owner?wr_iot_rebind_owner_observed(&rebind,result):
  wr_iot_activation_owner_observed(&backend,result);
}

int wr_iot_activation_prepare_radio_stop(void)
{
 if(initial_restart_retained()){return 0;}
 struct wr_iot_initial_off initial={0};
 struct wr_iot_control_request request={0};
 struct timespec now;unsigned char random[32];int guard,ok=0;
 static const char hex[]="0123456789abcdef";
 if(!wr_iot_rc_shutdown.active||wr_iot_rc_shutdown.pending||backend.busy||rebind.owner||
    wr_iot_rc_shutdown.radio_on_owned||wr_iot_rc_shutdown.radio_off_owned)return 0;
 /* A completed software CLOSE is not a physical-radio drain certificate.
  * Only the never-opened case is currently admitted; retain every other
  * owner's context and isolation without replaying or synthesizing OFF. */
 if(backend.phase!=WR_IOT_OWNER_IDLE&&backend.phase!=WR_IOT_OWNER_INITIAL_OFF)return 0;
 guard=wr_iot_service_guard_enter(1);if(guard!=1)return 0;
 /* A physical restart may replace the adapter after a previous INITIAL_OFF.
  * Capture a new never-opened proof each time. The old public OFF result keeps
  * its own identity and must not become a lease for the replacement adapter. */
 if(clock_gettime(CLOCK_MONOTONIC,&now)||now.tv_sec<=0||
    wr_iot_precreated_entropy(NULL,random,sizeof(random))!=(int)sizeof(random))goto done;
 for(unsigned i=0;i<16;i++){
  request.id[2*i]=hex[random[i]>>4];request.id[2*i+1]=hex[random[i]&15];
 }
 request.created=(unsigned long long)now.tv_sec;
 ok=wr_iot_initial_off_begin(&initial,&request);
 if(ok==1)physical_initial=initial;
 done:wr_iot_service_guard_leave(guard);return ok==1;
}

int wr_iot_rc_backend_initial_request(const struct wr_iot_initial_off *initial,
 const unsigned char *nonce,struct wr_iot_physical_initial_request *out)
{
 if(!out)return 0;
 memset(out,0,sizeof(*out));
 if(!wr_iot_rc_shutdown.active||wr_iot_rc_shutdown.pending||backend.busy||rebind.owner||
    backend.start.owner||backend.stop.owner||backend.start.admission.snapshot.active||
    backend.start.admission.snapshot.token||
    !((!backend.owner&&backend.phase==WR_IOT_OWNER_IDLE)||
      (backend.owner==getpid()&&backend.phase==WR_IOT_OWNER_INITIAL_OFF)))return 0;
 return wr_iot_initial_off_physical_request(initial,nonce,out);
}

int wr_iot_rc_backend_prepared_initial_request(const unsigned char *nonce,
 struct wr_iot_physical_initial_request *out)
{
 return wr_iot_rc_backend_initial_request(&physical_initial,nonce,out);
}

int wr_iot_rc_backend_closed(struct wr_iot_driver_closed_result *out)
{
 struct wr_iot_control_result result={0};
 if(!out)return 0;
 memset(out,0,sizeof(*out));
 if(rebind.owner){
  memcpy(result.id,rebind.stop.id,sizeof(result.id));result.created=rebind.stop.created;
  result.state=WR_IOT_RESULT_APPLIED;
  return wr_iot_rebind_owner_closed(&rebind,&result,out);
 }
 if(backend.phase!=WR_IOT_OWNER_OFF||backend.busy)return 0;
 memcpy(result.id,backend.stop.id,sizeof(result.id));
 result.created=backend.stop.created;result.state=WR_IOT_RESULT_APPLIED;
 return wr_iot_activation_owner_closed(&backend,&result,out);
}

int wr_iot_rc_restart_compose_needed(const struct wr_iot_request *saved)
{
 struct wr_iot_driver_closed_result closed={0};const struct wr_iot_request *active=NULL;
 if(!saved||(saved->enabled!=0&&saved->enabled!=1)||backend.busy||
    (rebind.owner&&(rebind.owner!=getpid()||rebind.busy)))return -1;
 if(wr_iot_rc_backend_closed(&closed))return 1;
 if(rebind.owner){if(rebind.phase==WR_REBIND_OWNER_ACTIVE)active=&rebind.start.input.request;}
 else if(backend.phase==WR_IOT_OWNER_ACTIVE)active=&backend.start.input.request;
 if(!active||active->enabled!=1)return -1;
 if(!saved->enabled)return 1;
#define COMPOSE_SAME(f) if(strncmp(saved->f,active->f,sizeof(saved->f)))return 1;
 COMPOSE_SAME(ssid) COMPOSE_SAME(password) COMPOSE_SAME(gateway)
 COMPOSE_SAME(mask) COMPOSE_SAME(first) COMPOSE_SAME(last)
#undef COMPOSE_SAME
 return 0;
}

static int quiesce_begin(struct wr_iot_rc_quiesce *s,
 const struct wr_iot_control_request *off,int shutdown)
{
 if(initial_restart_retained()){return 0;}
 struct wr_iot_control_result observed={0};
 struct wr_iot_driver_closed_result closed={0};
 struct wr_iot_request desired={0};
 int guard,accepted=0;
 if(!s||!off||s->owner||s->active||s->complete||s->busy||s->resume_needed||
    !wr_iot_rc_shutdown.active||(!shutdown&&wr_iot_rc_shutdown.pending)||backend.busy||
    (rebind.owner?rebind.owner:backend.owner)!=getpid()||off->request.enabled!=0||!off->created||
    !memchr(off->id,0,sizeof(off->id))||!wr_iot_control_id(off->id))return 0;
 guard=wr_iot_service_guard_enter(1);if(guard!=1)return 0;
#if WR_IOT_SAVED_CONFIG_SNAPSHOT_PREPARED == 1
 memset(&s->profile_binding,0,sizeof(s->profile_binding));
 memset(&s->profile_receipt,0,sizeof(s->profile_receipt));
#endif
 if(rebind.owner){
  if(rebind.owner!=getpid()||rebind.busy)goto done;
  if(rebind.phase==WR_REBIND_OWNER_OFF){
   if(!wr_iot_rc_backend_closed(&closed))goto done;
   memset(&s->desired,0,sizeof(s->desired));
   s->owner=getpid();s->complete=1;
   memcpy(s->id,rebind.stop.id,sizeof(s->id));s->created=rebind.stop.created;
   accepted=1;goto done;
  }
  if(rebind.phase!=WR_REBIND_OWNER_ACTIVE)goto done;
  memcpy(observed.id,rebind.start.input.id,sizeof(observed.id));
  observed.created=rebind.start.input.created;observed.state=WR_IOT_RESULT_APPLIED;
  if(!wr_iot_rebind_owner_observed(&rebind,&observed))goto done;
#if WR_IOT_SAVED_CONFIG_SNAPSHOT_PREPARED == 1
 /* Missing file history must not prevent safe OFF/shutdown. It remains absent
  * and the later no-reload consumer refuses without a legacy-key fallback. */
 if(!shutdown)(void)wr_iot_rc_profile_history_read(&s->profile_binding,&s->profile_receipt);
#endif
  desired=rebind.start.input.request;
  (void)wr_iot_rebind_owner_execute(&rebind,off);
  if(rebind.phase!=WR_REBIND_OWNER_STOP)goto done;
  s->owner=getpid();s->active=1;s->resume_needed=1;s->desired=desired;
  memcpy(s->id,rebind.stop.id,sizeof(s->id));s->created=rebind.stop.created;
  accepted=1;goto done;
 }
 if(backend.phase==WR_IOT_OWNER_OFF){
  if(!wr_iot_rc_backend_closed(&closed))goto done;
  memset(&s->desired,0,sizeof(s->desired));
  s->owner=getpid();s->complete=1;
  memcpy(s->id,backend.stop.id,sizeof(s->id));s->created=backend.stop.created;
  accepted=1;goto done;
 }
 if(backend.phase!=WR_IOT_OWNER_ACTIVE)goto done;
 memcpy(observed.id,backend.start.input.id,sizeof(observed.id));
 observed.created=backend.start.input.created;observed.state=WR_IOT_RESULT_APPLIED;
 if(!wr_iot_activation_owner_observed(&backend,&observed))goto done;
 /* Snapshot before OFF can clear the runner's original request. This is the
  * desired configuration for later explicit resume, not a startup baseline
  * to restore while the driver/network are still uncertain. */
#if WR_IOT_SAVED_CONFIG_SNAPSHOT_PREPARED == 1
 /* Missing file history must not prevent safe OFF/shutdown. It remains absent
  * and the later no-reload consumer refuses without a legacy-key fallback. */
 if(!shutdown)(void)wr_iot_rc_profile_history_read(&s->profile_binding,&s->profile_receipt);
#endif
 desired=backend.start.input.request;
 (void)wr_iot_activation_owner_execute(&backend,off,0,0,0);
 if(backend.phase!=WR_IOT_OWNER_STOP)goto done;
 s->owner=getpid();s->active=1;s->resume_needed=1;s->desired=desired;
 memcpy(s->id,backend.stop.id,sizeof(s->id));s->created=backend.stop.created;
 accepted=1;
 done:memset(&desired,0,sizeof(desired));wr_iot_service_guard_leave(guard);return accepted;
}
int wr_iot_rc_quiesce_begin(struct wr_iot_rc_quiesce *s,const struct wr_iot_control_request *off)
{return quiesce_begin(s,off,0);}
int wr_iot_rc_quiesce_shutdown_begin(struct wr_iot_rc_quiesce *s,const struct wr_iot_control_request *off)
{
 int accepted;
 if(wr_iot_rc_shutdown.pending!=SIGTERM
#ifdef SIGQUIT
    &&wr_iot_rc_shutdown.pending!=SIGQUIT
#endif
   )return 0;
 accepted=quiesce_begin(s,off,1);
 if(accepted){
  volatile unsigned char *p=(volatile unsigned char *)&s->desired;size_t n=sizeof(s->desired);
  while(n--)*p++=0;
  s->resume_needed=0;
 }
 return accepted;
}
int wr_iot_rc_quiesce_advance(struct wr_iot_rc_quiesce *s,
 struct wr_iot_driver_closed_result *out)
{
 int guard,ok=0;
 if(!out)return 0;
 memset(out,0,sizeof(*out));
 if(!s||s->owner!=getpid()||s->busy||!wr_iot_rc_shutdown.active||
    (rebind.owner?rebind.owner:backend.owner)!=getpid()||backend.busy||!s->created||
    !memchr(s->id,0,sizeof(s->id))||!wr_iot_control_id(s->id))return 0;
 if((!s->active&&!s->complete)||
    strcmp(s->id,rebind.owner?rebind.stop.id:backend.stop.id)||
    s->created!=(rebind.owner?rebind.stop.created:backend.stop.created))return 0;
 guard=wr_iot_service_guard_enter(1);if(guard!=1)return 0;
 s->busy=1;
 if(s->active){
  if(rebind.owner)(void)wr_iot_rebind_owner_continue(&rebind,s->id,s->created);
  else (void)wr_iot_activation_owner_continue(&backend,s->id,s->created);
 }
 if((rebind.owner?rebind.phase==WR_REBIND_OWNER_OFF:backend.phase==WR_IOT_OWNER_OFF)&&
    wr_iot_rc_backend_closed(out)){
  s->active=0;s->complete=1;ok=1;
 }
 s->busy=0;wr_iot_service_guard_leave(guard);return ok;
}

int wr_iot_rc_rebind_begin(const struct wr_iot_control_request *request,
 const struct wr_iot_physical_stop_request *physical)
{
 if(initial_restart_retained()){return 0;}
 struct wr_iot_rc_mode mode={0};int guard,ok=0;
 if(rebind.owner){
  if(!request||!physical||!wr_iot_rc_shutdown.active||wr_iot_rc_shutdown.pending)return 0;
  guard=wr_iot_service_guard_enter(1);if(guard!=1)return 0;
  if(wr_iot_rc_mode_read(&mode)==1)
   ok=wr_iot_rebind_owner_restart(&rebind,request,physical,mode.router,mode.radio,mode.mode);
  wr_iot_service_guard_leave(guard);return ok;
 }

 if(!request||!physical||rebind.owner||rebind.busy||backend.owner!=getpid()||backend.busy||
    backend.phase!=WR_IOT_OWNER_OFF||!wr_iot_rc_shutdown.active||wr_iot_rc_shutdown.pending||
    physical->action!=WR_STOP_RELEASE||!wr_iot_physical_stop_request_valid(physical)||
    request->request.enabled!=1||!request->created||
    !memchr(request->id,0,sizeof(request->id))||!wr_iot_control_id(request->id)||
    !strcmp(request->id,backend.start.input.id)||!strcmp(request->id,backend.stop.id)||
    request->created<backend.stop.created||request->created<backend.start.input.created||
    backend.start.owner!=getpid()||backend.start.busy||backend.stop.owner!=getpid()||
    backend.start.phase!=WR_IOT_RUN_STOPPED||backend.start.admission.snapshot.active||
    backend.start.admission.snapshot.token||backend.stop.active!=&backend.start||
    !backend.stop.complete||backend.stop.busy||backend.stop.stop.phase!=WR_IOT_STOP_COMPLETE||
    backend.stop.stop.guard||backend.stop.stop.disable.services.settings.active||
    backend.stop.stop.disable.services.settings.token||
    backend.stop.stop.close.phase!=WR_IOT_CLOSE_OWNER_RELEASED||
    physical->epoch!=backend.start.open.attempt.identity.adapter_epoch||
    physical->generation!=backend.start.open.attempt.identity.device_generation||
    physical->open_token!=backend.stop.stop.close.request.open_token||
    physical->closed_serial!=backend.stop.stop.close_serial)return 0;
 /* Old OFF evidence is retained provenance, not a fresh old-epoch lease.
  * The rebind runner obtains fresh new-Main/physical RELEASE observations
  * before any staging. Never rewrite old receipts to the new epoch. */
 guard=wr_iot_service_guard_enter(1);if(guard!=1)return 0;
 if(wr_iot_rc_mode_read(&mode)==1)
  ok=wr_iot_rebind_owner_begin(&rebind,request,physical,mode.router,mode.radio,mode.mode);
 wr_iot_service_guard_leave(guard);return ok;
}

int wr_iot_rc_rebind_active_current(const struct wr_iot_control_request *request,
 const struct wr_iot_physical_stop_request *physical,const struct wr_iot_driver_identity *identity)
{
 struct wr_iot_control_result result={0};unsigned char a[64],b[64];
 if(!request||!physical||!identity||!wr_iot_rc_shutdown.active||wr_iot_rc_shutdown.pending||
    rebind.owner!=getpid()||rebind.busy||rebind.phase!=WR_REBIND_OWNER_ACTIVE||
    !request->created||request->request.enabled!=1||
    !memchr(request->id,0,sizeof(request->id))||!wr_iot_control_id(request->id)||
    strcmp(request->id,rebind.start.input.id)||request->created!=rebind.start.input.created||
    identity->adapter_epoch!=rebind.start.start.identity.adapter_epoch||
    identity->device_generation!=rebind.start.start.identity.device_generation||
    !wr_iot_physical_stop_request_encode(a,sizeof(a),physical)||
    !wr_iot_physical_stop_request_encode(b,sizeof(b),&rebind.start.start.physical)||
    memcmp(a,b,sizeof(a)))return 0;
#define SAME(f) if(!memchr(request->request.f,0,sizeof(request->request.f))||strcmp(request->request.f,rebind.start.input.request.f))return 0;
 SAME(ssid) SAME(password) SAME(gateway) SAME(mask) SAME(first) SAME(last)
#undef SAME
 memcpy(result.id,request->id,sizeof(result.id));result.created=request->created;
 result.state=WR_IOT_RESULT_APPLIED;
 return wr_iot_rebind_owner_observed(&rebind,&result);
}

int wr_iot_rc_rebind_shutdown_closed(const struct wr_iot_control_result *on,
 const struct wr_iot_physical_stop_request *physical,const struct wr_iot_driver_identity *identity,
 const struct wr_iot_rc_quiesce *off,struct wr_iot_driver_closed_result *out)
{
 struct wr_iot_control_result result={0};struct wr_iot_driver_closed_result closed={0};
 unsigned char a[64],b[64];
 if(!out)return 0;
 memset(out,0,sizeof(*out));
 if(!on||!physical||!identity||!off||!wr_iot_rc_shutdown.active||
    (wr_iot_rc_shutdown.pending!=SIGTERM
#ifdef SIGQUIT
     &&wr_iot_rc_shutdown.pending!=SIGQUIT
#endif
    )||rebind.owner!=getpid()||rebind.busy||rebind.phase!=WR_REBIND_OWNER_OFF||
    !memchr(on->id,0,sizeof(on->id))||!wr_iot_control_id(on->id)||
    !on->created||strcmp(on->id,rebind.start.input.id)||on->created!=rebind.start.input.created||
    off->owner!=getpid()||off->busy||off->active||!off->complete||off->resume_needed||
    !memchr(off->id,0,sizeof(off->id))||strcmp(off->id,rebind.stop.id)||off->created!=rebind.stop.created||
    identity->adapter_epoch!=rebind.start.start.identity.adapter_epoch||
    identity->device_generation!=rebind.start.start.identity.device_generation||
    !wr_iot_physical_stop_request_encode(a,sizeof(a),physical)||
    !wr_iot_physical_stop_request_encode(b,sizeof(b),&rebind.start.start.physical)||memcmp(a,b,sizeof(a)))return 0;
 memcpy(result.id,off->id,sizeof(result.id));result.created=off->created;result.state=WR_IOT_RESULT_APPLIED;
 if(!wr_iot_rebind_owner_closed(&rebind,&result,&closed)||
    closed.adapter_epoch!=identity->adapter_epoch||closed.device_generation!=identity->device_generation)return 0;
 *out=closed;return 1;
}

int wr_iot_rc_rebind_preopen_rejected(const struct wr_iot_control_result *on,
 const struct wr_iot_physical_stop_request *physical,const struct wr_iot_driver_identity *identity)
{
 struct wr_iot_driver_identity current={0};unsigned char a[64],b[64];unsigned i;int guard,ok;
 if(!on||!physical||!identity||!wr_iot_rc_shutdown.active||
    (wr_iot_rc_shutdown.pending!=SIGTERM
#ifdef SIGQUIT
     &&wr_iot_rc_shutdown.pending!=SIGQUIT
#endif
    )||rebind.owner!=getpid()||rebind.busy||rebind.phase!=WR_REBIND_OWNER_REJECTED||
    rebind.start.owner!=getpid()||rebind.start.busy||rebind.start.phase!=WR_IOT_RUN_REJECTED||
    !memchr(on->id,0,sizeof(on->id))||!wr_iot_control_id(on->id)||!on->created||
    strcmp(on->id,rebind.start.input.id)||on->created!=rebind.start.input.created||
    rebind.start.start.admission.snapshot.active||rebind.start.start.admission.snapshot.token||
    (rebind.start.start.admission.mutation_started&&rebind.start.rollback.phase!=WR_IOT_ROLL_DONE)||
    (rebind.start.open.phase!=WR_REBIND_OPEN_IDLE&&rebind.start.open.phase!=WR_REBIND_OPEN_NOT_SUBMITTED)||
    rebind.start.open.busy||rebind.start.close.owner||
    rebind.start.open.attempt.identity.adapter_epoch||rebind.start.open.attempt.identity.device_generation||
    identity->adapter_epoch!=rebind.start.start.identity.adapter_epoch||
    identity->device_generation!=rebind.start.start.identity.device_generation||
    !wr_iot_physical_stop_request_encode(a,sizeof(a),physical)||
    !wr_iot_physical_stop_request_encode(b,sizeof(b),&rebind.start.start.physical)||memcmp(a,b,sizeof(a)))return 0;
 for(i=0;i<16;i++)if(rebind.start.open.attempt.request_id[i])return 0;
 guard=wr_iot_service_guard_enter(1);if(guard!=1)return 0;
 ok=!if_nametoindex("br-iot")&&wr_iot_request_disabled_current()&&wr_iot_bss_is_down()&&
  wr_iot_dns_activation_recovery_state()==0&&
  wr_iot_rebind_configuration_current(physical,rebind.start.start.open_id,&current)&&
  current.adapter_epoch==identity->adapter_epoch&&current.device_generation==identity->device_generation&&
  !if_nametoindex("br-iot")&&wr_iot_request_disabled_current()&&wr_iot_bss_is_down()&&
  wr_iot_dns_activation_recovery_state()==0;
 wr_iot_service_guard_leave(guard);return ok;
}

int wr_iot_rc_backend_initial_shutdown_prepare(const struct wr_iot_control_request *off,
 const struct wr_iot_initial_shutdown_owner *owner)
{
 if(initial_restart_retained()){return 0;}
 struct wr_iot_initial_off candidate={0};int guard,ok=0;
 if(!off||!wr_iot_initial_shutdown_current(owner)||!wr_iot_rc_boot_idle())return 0;
 guard=wr_iot_service_guard_enter(1);if(guard!=1)return 0;
 if(wr_iot_initial_shutdown_current(owner)&&wr_iot_rc_boot_idle()&&
    wr_iot_initial_off_begin_shutdown(&candidate,off,owner)&&
    wr_iot_initial_shutdown_current(owner)&&wr_iot_rc_boot_idle()){
  physical_initial=candidate;ok=1;
 }
 wr_iot_service_guard_leave(guard);return ok;
}
int wr_iot_rc_backend_shutdown_initial_request(const struct wr_iot_initial_shutdown_owner *owner,
 const unsigned char *nonce,struct wr_iot_physical_initial_request *out)
{
 if(!out)return 0;
 memset(out,0,sizeof(*out));
 if(!wr_iot_initial_shutdown_current(owner)||!wr_iot_rc_boot_idle())return 0;
 return wr_iot_initial_off_request_shutdown(&physical_initial,nonce,out,owner);
}

/* A mailbox APPLIED result cannot release admission around an unarmed ACTIVE
 * backend. OFF retains its existing terminal behavior and does not arm. */
int wr_iot_rc_backend_applied_route(const char *id,unsigned long long created)
{
 struct wr_iot_control_result result={0};int guard,ok=0,active=0;
 if(!id||!created||!wr_iot_control_id(id)||initial_restart_retained()||
    wr_iot_rc_shutdown.active!=1||wr_iot_rc_shutdown.radio_on_owned||
    wr_iot_rc_shutdown.radio_off_owned)return 0;
 guard=wr_iot_service_guard_enter(1);if(guard!=1)return 0;
 if(rebind.owner){
  if(rebind.owner!=getpid()||rebind.busy)goto done;
  active=rebind.phase==WR_REBIND_OWNER_ACTIVE;
  if(!active){ok=rebind.phase==WR_REBIND_OWNER_OFF&&
   !strcmp(id,rebind.stop.id)&&created==rebind.stop.created;goto done;}
 }else{
  if(backend.owner!=getpid()||backend.busy)goto done;
  active=backend.phase==WR_IOT_OWNER_ACTIVE;
  if(!active){
   if(backend.phase==WR_IOT_OWNER_OFF)ok=!strcmp(id,backend.stop.id)&&created==backend.stop.created;
   else if(backend.phase==WR_IOT_OWNER_INITIAL_OFF)ok=!strcmp(id,backend.initial_off.id)&&created==backend.initial_off.created;
   goto done;
  }
 }
 if(!wr_iot_rc_normal_shutdown_terminal_arm_ready())goto done;
 memcpy(result.id,id,sizeof(result.id));result.created=created;result.state=WR_IOT_RESULT_APPLIED;
 if(!wr_iot_rc_backend_observed(&result)||!wr_iot_rc_normal_shutdown_terminal_arm_ready())goto done;
#if WR_IOT_SAVED_CONFIG_SNAPSHOT_PREPARED == 1
 /* File provenance may be unavailable in a legacy startup. Do not prevent
  * safe ACTIVE/shutdown completion: later reload0 must refuse missing proof.
  * This never substitutes file identity for the ACTIVE observer above. */
 (void)wr_iot_rc_profile_history_active();
 if(!wr_iot_rc_backend_observed(&result)||!wr_iot_rc_normal_shutdown_terminal_arm_ready())goto done;
#endif
 wr_iot_rc_normal_shutdown_arm_commit();ok=1;
 done:wr_iot_service_guard_leave(guard);return ok;
}

/* Diagnostics only: record why the current activation state could not be
 * captured. Logged once per change because RC rechecks it on every step. */
#define CAPTURE_REFUSED(text) do{*reason=(text);return 0;}while(0)
static int config_backend_capture(struct wr_iot_config_backend *out,const char **reason,int *kind)
{
 struct wr_iot_config_backend candidate={0};
 struct wr_iot_control_result result={0};int fd,active=0;
 if(!out)CAPTURE_REFUSED("no output");
 if(initial_restart_retained())CAPTURE_REFUSED("initial restart retained");
 if(wr_iot_rc_shutdown.active!=1)CAPTURE_REFUSED("mailbox admission not active");
 if(wr_iot_rc_shutdown.radio_on_owned)CAPTURE_REFUSED("radio ON owned");
 if(wr_iot_rc_shutdown.radio_off_owned)CAPTURE_REFUSED("radio OFF owned");
 if(!wr_iot_rc_normal_shutdown_terminal_arm_ready())CAPTURE_REFUSED("normal shutdown route not ready");
 fd=wr_iot_service_guard_dup();if(fd<0||close(fd))CAPTURE_REFUSED("service guard not held");
 if(rebind.owner){
  if(rebind.owner!=getpid())CAPTURE_REFUSED("rebind owned by another process");
  if(rebind.busy)CAPTURE_REFUSED("rebind busy");
  if(rebind.phase==WR_REBIND_OWNER_ACTIVE){
   candidate.kind=WR_IOT_CONFIG_BACKEND_REBIND_ACTIVE;active=1;memcpy(result.id,rebind.start.input.id,sizeof(result.id));
   result.created=rebind.start.input.created;
  }else if(rebind.phase==WR_REBIND_OWNER_OFF){
   candidate.kind=WR_IOT_CONFIG_BACKEND_REBIND_OFF;memcpy(result.id,rebind.stop.id,sizeof(result.id));result.created=rebind.stop.created;
  }else {*kind=(int)rebind.phase;CAPTURE_REFUSED("rebind phase not editable");}
 }else{
  if(backend.busy)CAPTURE_REFUSED("activation backend busy");
  if(!backend.owner&&backend.phase==WR_IOT_OWNER_IDLE&&wr_iot_rc_boot_idle()){
   candidate.kind=WR_IOT_CONFIG_BACKEND_IDLE;*out=candidate;return 1;
  }
  *kind=(int)backend.phase;
  if(backend.owner!=getpid())CAPTURE_REFUSED("activation backend has no owner in this process");
  if(backend.phase==WR_IOT_OWNER_REJECTED &&
     backend.start.phase==WR_IOT_RUN_REJECTED &&
     !backend.start.prior_closed.valid &&
     !backend.start.admission.snapshot.active &&
     !backend.start.admission.snapshot.token &&
     !if_nametoindex("br-iot") && wr_iot_request_initial_off_current() &&
     wr_iot_bss_is_down() && wr_iot_dns_activation_recovery_state()==0){
   candidate.kind=WR_IOT_CONFIG_BACKEND_ROLLED_BACK;
   memcpy(candidate.id,backend.start.input.id,sizeof(candidate.id));
   candidate.created=backend.start.input.created;
   *out=candidate;return 1;
  }
  if(backend.phase==WR_IOT_OWNER_ACTIVE){
   candidate.kind=WR_IOT_CONFIG_BACKEND_ACTIVE;active=1;memcpy(result.id,backend.start.input.id,sizeof(result.id));
   result.created=backend.start.input.created;
  }else if(backend.phase==WR_IOT_OWNER_OFF){
   candidate.kind=WR_IOT_CONFIG_BACKEND_OFF;memcpy(result.id,backend.stop.id,sizeof(result.id));result.created=backend.stop.created;
  }else if(backend.phase==WR_IOT_OWNER_INITIAL_OFF){
   candidate.kind=WR_IOT_CONFIG_BACKEND_INITIAL_OFF;memcpy(result.id,backend.initial_off.id,sizeof(result.id));result.created=backend.initial_off.created;
  }else CAPTURE_REFUSED("activation phase not editable");
 }
 *kind=(int)candidate.kind;
 if(active&&!wr_iot_rc_shutdown.normal_route_armed)
  CAPTURE_REFUSED("active network has no armed normal shutdown route");
 result.state=WR_IOT_RESULT_APPLIED;
 if(!wr_iot_rc_backend_observed(&result))CAPTURE_REFUSED("current activation readback refused");
 memcpy(candidate.id,result.id,sizeof(candidate.id));candidate.created=result.created;
 *out=candidate;return 1;
}
#undef CAPTURE_REFUSED
int wr_iot_rc_config_backend_capture(struct wr_iot_config_backend *out)
{
 static const char *last_reason;static int last_kind=-1;
 const char *reason=NULL;int kind=-1,ok;
 ok=config_backend_capture(out,&reason,&kind);
 if(ok){last_reason=NULL;last_kind=-1;return 1;}
 if(reason!=last_reason||kind!=last_kind){
  /* code: owner phase before backend selection, backend kind after it. */
  syslog(LOG_NOTICE,"IoT configuration: activation state capture refused: %s (code=%d)",
         reason?reason:"unknown",kind);
  last_reason=reason;last_kind=kind;
 }
 return 0;
}
int wr_iot_rc_config_backend_current(const struct wr_iot_config_backend *expected)
{
 struct wr_iot_config_backend current={0};
 return expected&&expected->kind&&memchr(expected->id,0,sizeof(expected->id))&&
  wr_iot_rc_config_backend_capture(&current)&&current.kind==expected->kind&&
  current.created==expected->created&&!strcmp(current.id,expected->id);
}
