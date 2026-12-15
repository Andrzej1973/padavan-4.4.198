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
static void log_active_observation(const char *failure)
{
 static const char *last_failure;
 if(failure&&(!last_failure||strcmp(failure,last_failure)))
  syslog(LOG_NOTICE,"IoT active readback refused: %s",failure);
 last_failure=failure;
}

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
  if(s->phase==WR_IOT_OWNER_ACTIVE)
   log_active_observation("active runner owner or busy state");
  return 0;
 }
 guard=wr_iot_service_guard_enter(1);
 if(guard!=1){
  if(s->phase==WR_IOT_OWNER_ACTIVE)
   log_active_observation("active runner service guard");
  return 0;
 }
 if(s->phase==WR_IOT_OWNER_ACTIVE&&a->phase==WR_IOT_RUN_ACTIVE&&
    a->commit.phase==WR_IOT_COMMIT_ACTIVE&&a->commit.owner==getpid()&&
    a->open.owner==getpid()&&a->open.phase==WR_IOT_OPEN_CONFIRMED&&
    a->network.phase==WR_IOT_NET_READY&&
    !strcmp(r->id,a->input.id)&&r->created==a->input.created){
  struct wr_iot_driver_open_current_result current;
  const struct wr_iot_request *request=&a->input.request;
  const char *failure=NULL;
  if(!wr_iot_request_snapshot_expected_current(&a->admission.snapshot))
   failure="settings snapshot";
  else if(!wr_iot_request_stage_matches(request))
   failure="staged settings";
  else if(!wr_iot_network_check(request->gateway,request->mask,request->first,request->last))
   failure="network configuration";
  else if(!wr_iot_bridge_address_matches(request->gateway,request->mask))
   failure="bridge address";
  else if(!wr_iot_network_services_ready(request->gateway))
   failure="network services";
  else if(!wr_iot_active_filter_observed_current())
   failure="active isolation filter";
  else if(!wr_iot_driver_open_current_read(&a->open.attempt,&current))
   failure="driver OPEN readback";
  else if(current.adapter_epoch!=a->open.attempt.identity.adapter_epoch||
          current.device_generation!=a->open.attempt.identity.device_generation||
          !current.open_token||current.open_token!=a->commit.open_token)
   failure="driver OPEN identity";
  else if(wr_iot_dns_activation_recovery_state()!=0)
   failure="DNS recovery";
  else if(!wr_iot_request_snapshot_expected_current(&a->admission.snapshot))
   failure="settings snapshot changed during readback";
  log_active_observation(failure);
  ok=!failure;
 }else if(s->phase==WR_IOT_OWNER_ACTIVE){
  log_active_observation(strcmp(r->id,a->input.id)||r->created!=a->input.created?
   "active request identity":"active runner phases");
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
