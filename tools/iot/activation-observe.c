#include <string.h>
#include <syslog.h>
#include <unistd.h>
#include <net/if.h>
#include "activation-observe.h"
#include "service-guard.h"
#include "request-stage.h"
#include "network-check.h"
#include "bridge.h"
#include "quarantine.h"
#include "dns-activation.h"
/* Diagnostics only: name the first refused ACTIVE observation condition.
 * Logged once per change; callers recheck this on every RC step. */
static void observe_refused(const char *reason,int a,int b)
{
 static const char *last;static int last_a=-1,last_b=-1;
 if(reason==last&&a==last_a&&b==last_b)return;
 last=reason;last_a=a;last_b=b;
 if(reason)syslog(LOG_NOTICE,"IoT activation readback refused: %s (%d/%d)",reason,a,b);
}
#define OBSERVE_STEP(test,text) do{if(!(test)){reason=(text);goto refused;}}while(0)
static int observe_active(const struct wr_iot_start_runner *a)
{
 struct wr_iot_driver_open_current_result current;
 const struct wr_iot_request *request=&a->input.request;
 const char *reason=NULL;
 /* Same conditions in the same order as the former && chain. */
 OBSERVE_STEP(wr_iot_request_snapshot_expected_current(&a->admission.snapshot),
  "startup snapshot not current");
 OBSERVE_STEP(wr_iot_request_stage_matches(request),"staged NVRAM request differs");
 OBSERVE_STEP(wr_iot_network_check(request->gateway,request->mask,request->first,request->last),
  "network check failed");
 OBSERVE_STEP(wr_iot_bridge_address_matches(request->gateway,request->mask),
  "br-iot address differs");
 OBSERVE_STEP(wr_iot_network_services_ready(request->gateway),"DNS/DHCP services not ready");
 OBSERVE_STEP(wr_iot_active_filter_observed_current(),"active firewall filter not current");
 OBSERVE_STEP(wr_iot_driver_open_current_read(&a->open.attempt,&current),
  "driver OPEN receipt unreadable");
 OBSERVE_STEP(current.adapter_epoch==a->open.attempt.identity.adapter_epoch,
  "driver adapter epoch changed");
 OBSERVE_STEP(current.device_generation==a->open.attempt.identity.device_generation,
  "driver device generation changed");
 OBSERVE_STEP(current.open_token&&current.open_token==a->commit.open_token,
  "driver OPEN token differs");
 OBSERVE_STEP(wr_iot_dns_activation_recovery_state()==0,"DNS activation recovery pending");
 OBSERVE_STEP(wr_iot_request_snapshot_expected_current(&a->admission.snapshot),
  "startup snapshot changed during readback");
 observe_refused(NULL,0,0);return 1;
 refused:
 observe_refused(reason,a->admission.snapshot.active,a->admission.snapshot.token);
 return 0;
}
#undef OBSERVE_STEP
int wr_iot_activation_owner_observed(const struct wr_iot_activation_owner *s,
 const struct wr_iot_control_result *r)
{
 const struct wr_iot_start_runner *a;int guard,ok=0;
 if(!s||!r||s->owner!=getpid()||s->busy||r->state!=WR_IOT_RESULT_APPLIED||
    !r->created||!memchr(r->id,0,sizeof(r->id))||!wr_iot_control_id(r->id))return 0;
 if(s->phase==WR_IOT_OWNER_INITIAL_OFF){
  if(strcmp(r->id,s->initial_off.id)||r->created!=s->initial_off.created)return 0;
  guard=wr_iot_service_guard_enter(1);if(guard!=1)return 0;
  ok=wr_iot_initial_off_observed(&s->initial_off);
  wr_iot_service_guard_leave(guard);return ok;
 }
 a=&s->start;
 if(a->owner!=getpid()||a->busy){
  if(s->phase==WR_IOT_OWNER_ACTIVE)observe_refused("runner not owned or busy",a->busy,0);
  return 0;
 }
 guard=wr_iot_service_guard_enter(1);if(guard!=1)return 0;
 if(s->phase==WR_IOT_OWNER_ACTIVE&&a->phase==WR_IOT_RUN_ACTIVE&&
    a->commit.phase==WR_IOT_COMMIT_ACTIVE&&a->commit.owner==getpid()&&
    a->open.owner==getpid()&&a->open.phase==WR_IOT_OPEN_CONFIRMED&&
    a->network.phase==WR_IOT_NET_READY&&
    !strcmp(r->id,a->input.id)&&r->created==a->input.created){
  ok=observe_active(a);
 }else if(s->phase==WR_IOT_OWNER_ACTIVE){
  /* Phases of runner/commit/open/network, then identity, as one code. */
  observe_refused(strcmp(r->id,a->input.id)||r->created!=a->input.created?
   "result identity differs from active request":"active runner phases incomplete",
   (int)a->phase*100+(int)a->commit.phase*10+(int)a->open.phase,(int)a->network.phase);
 }else if(s->phase==WR_IOT_OWNER_OFF&&a->phase==WR_IOT_RUN_STOPPED&&
          s->stop.owner==getpid()&&s->stop.active==a&&s->stop.complete&&!s->stop.busy&&
          s->stop.stop.phase==WR_IOT_STOP_COMPLETE&&!s->stop.stop.guard&&
          !a->admission.snapshot.active&&!a->admission.snapshot.token&&
          !s->stop.stop.disable.services.settings.active&&
          !s->stop.stop.disable.services.settings.token&&
          s->stop.stop.close.phase==WR_IOT_CLOSE_OWNER_RELEASED&&
          !strcmp(r->id,s->stop.id)&&r->created==s->stop.created){
  struct wr_iot_driver_closed_result closed;
  ok=wr_iot_request_disabled_current()&&!if_nametoindex("br-iot")&&
   wr_iot_bss_is_down()&&wr_iot_dns_activation_recovery_state()==0&&
   wr_iot_driver_attempt_closed(&a->open.attempt,&closed)&&
   closed.adapter_epoch==a->open.attempt.identity.adapter_epoch&&
   closed.device_generation==a->open.attempt.identity.device_generation&&
   closed.open_token&&closed.open_token==s->stop.stop.close.request.open_token&&
   closed.close_serial&&closed.close_serial==s->stop.stop.close_serial&&
   wr_iot_request_disabled_current()&&!if_nametoindex("br-iot")&&wr_iot_bss_is_down();
 }
 wr_iot_service_guard_leave(guard);return ok;
}

int wr_iot_activation_owner_closed(const struct wr_iot_activation_owner *s,
 const struct wr_iot_control_result *r,struct wr_iot_driver_closed_result *out)
{
 struct wr_iot_driver_closed_result closed={0};int guard,ok=0;
 if(!out)return 0;
 memset(out,0,sizeof(*out));
 if(!s||!r||s->owner!=getpid()||s->busy||s->phase!=WR_IOT_OWNER_OFF)return 0;
 /* Keep the service guard continuously held across the full existing OFF
  * observation and the second driver read. The nested observer balances only
  * its own guard level. Never reconstruct ownership from public mailbox data. */
 guard=wr_iot_service_guard_enter(1);if(guard!=1)return 0;
 if(wr_iot_activation_owner_observed(s,r)&&
    wr_iot_driver_attempt_closed(&s->start.open.attempt,&closed)&&
    closed.adapter_epoch==s->start.open.attempt.identity.adapter_epoch&&
    closed.device_generation==s->start.open.attempt.identity.device_generation&&
    closed.open_token&&closed.open_token==s->stop.stop.close.request.open_token&&
    closed.close_serial&&closed.close_serial==s->stop.stop.close_serial){
  *out=closed;ok=1;
 }
 wr_iot_service_guard_leave(guard);return ok;
}
